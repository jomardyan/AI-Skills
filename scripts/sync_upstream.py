#!/usr/bin/env python3
"""Vendor the upstream skills into skills/universal-skill, as pinned in sources.lock.json.

Usage
  python scripts/sync_upstream.py --check     Verify vendored files match the lock (offline)
  python scripts/sync_upstream.py             Re-vendor every source at its pinned commit
  python scripts/sync_upstream.py --update    Move pins to the latest upstream commit, then vendor
  python scripts/sync_upstream.py --record    Rewrite checksums after an intentional patch change

Upstream content is treated as data. Nothing from it is executed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "sources.lock.json"
SKILL_DIR = ROOT / "skills" / "universal-skill"


class SyncError(RuntimeError):
    pass


def load_lock() -> dict:
    return json.loads(LOCK.read_text(encoding="utf-8"))


def save_lock(lock: dict) -> None:
    LOCK.write_bytes((json.dumps(lock, indent=2) + "\n").encode("utf-8"))


def tree_hash(folder: Path) -> str:
    """SHA-256 over relative paths and file bytes, independent of OS and file times."""
    digest = hashlib.sha256()
    files = sorted(
        (p for p in folder.rglob("*") if p.is_file() and not {"__pycache__", ".DS_Store"}.intersection(p.parts)),
        key=lambda p: p.relative_to(folder).as_posix(),
    )
    for path in files:
        digest.update(path.relative_to(folder).as_posix().encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args: str, cwd: Path) -> str:
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
    result = subprocess.run(
        ["git", "-c", "core.autocrlf=false", "-c", "core.symlinks=true", *args],
        cwd=cwd, env=env, capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise SyncError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def checkout(source: dict, work: Path, update: bool) -> Path:
    target = work / source["module"]
    target.mkdir(parents=True)
    git("init", "--quiet", cwd=target)
    git("remote", "add", "origin", f"https://github.com/{source['repo']}.git", cwd=target)
    ref = "HEAD" if update else source["commit"]
    git("fetch", "--quiet", "--depth", "1", "origin", ref, cwd=target)
    git("checkout", "--quiet", "FETCH_HEAD", cwd=target)
    source["commit"] = git("rev-parse", "HEAD", cwd=target)
    return target


def safe_path(repo_dir: Path, relative: str) -> Path:
    """Resolve an upstream path. Refuse symlinks and anything that leaves the checkout."""
    current = repo_dir
    for part in Path(relative).parts:
        current = current / part
        if current.is_symlink():
            raise SyncError(f"Symlinks are not allowed in upstream content: {relative}")
    root = repo_dir.resolve()
    resolved = current.resolve()
    if root != resolved and root not in resolved.parents:
        raise SyncError(f"Upstream path leaves the repository: {relative}")
    return current


def reject_links(folder: Path) -> None:
    links = [p for p in folder.rglob("*") if p.is_symlink()]
    if links:
        raise SyncError(f"Symlinks are not allowed in upstream content: {links}")


def apply_patches(module_dir: Path, patches: list) -> None:
    for patch in patches:
        path = module_dir / patch["file"]
        text = path.read_bytes().decode("utf-8")
        count = text.count(patch["find"])
        if count != 1:
            raise SyncError(
                f"Patch for {path} expects one match, found {count}. "
                "Upstream changed, review the patch in sources.lock.json."
            )
        path.write_bytes(text.replace(patch["find"], patch["replace"]).encode("utf-8"))


def stage(source: dict, repo_dir: Path, staging: Path) -> None:
    """Copy, rename and patch one module in a temporary folder."""
    origin = safe_path(repo_dir, source["path"])
    if not safe_path(repo_dir, f"{source['path']}/SKILL.md").is_file():
        raise SyncError(f"{source['repo']} no longer has {source['path']}/SKILL.md")
    reject_links(origin)

    staged = staging / "modules" / source["module"]
    shutil.copytree(origin, staged)
    (staged / "SKILL.md").rename(staged / "GUIDE.md")
    extra = [p for p in staged.rglob("*") if p.name.lower() == "skill.md"]
    if extra:
        raise SyncError(f"Upstream added nested skill files: {extra}")
    apply_patches(staged, source.get("patches", []))
    source["sha256"] = tree_hash(staged)

    if source.get("license_file"):
        license_file = safe_path(repo_dir, source["license_file"])
        if not license_file.is_file():
            raise SyncError(f"{source['repo']} no longer has {source['license_file']}")
        (staging / "licenses").mkdir(exist_ok=True)
        target = staging / "licenses" / f"{source['module']}.txt"
        shutil.copyfile(license_file, target)
        source["license_sha256"] = file_hash(target)


def publish(sources: list, staging: Path) -> None:
    """Swap staged modules in. Any failure restores every module that was already swapped."""
    for folder in (SKILL_DIR / "modules", SKILL_DIR / "licenses"):
        folder.mkdir(parents=True, exist_ok=True)
    changes = []
    for source in sources:
        name = source["module"]
        changes.append((staging / "modules" / name, SKILL_DIR / "modules" / name))
        if source.get("license_file"):
            changes.append((staging / "licenses" / f"{name}.txt", SKILL_DIR / "licenses" / f"{name}.txt"))

    # The work folder shares a filesystem with the targets, so swaps are plain renames.
    work = Path(tempfile.mkdtemp(prefix=".sync-", dir=SKILL_DIR))
    swapped = []
    try:
        for index, (staged, target) in enumerate(changes):
            incoming, previous = work / f"new-{index}", work / f"old-{index}"
            if staged.is_dir():
                shutil.copytree(staged, incoming)
            else:
                shutil.copy2(staged, incoming)
            had_previous = target.exists()
            if had_previous:
                os.rename(target, previous)
            swapped.append((target, previous if had_previous else None))
            os.rename(incoming, target)
    except BaseException:
        for target, previous in reversed(swapped):
            if target.is_dir():
                shutil.rmtree(target)
            elif target.exists():
                target.unlink()
            if previous:
                os.rename(previous, target)
        raise
    finally:
        shutil.rmtree(work, ignore_errors=True)


def check(lock: dict) -> list:
    problems = []
    expected = {s["module"] for s in lock["sources"]}
    modules = SKILL_DIR / "modules"
    actual = {p.name for p in modules.iterdir() if p.is_dir()} if modules.is_dir() else set()
    if expected != actual:
        problems.append(f"Module folders {sorted(actual)} do not match the lock {sorted(expected)}")
    for source in lock["sources"]:
        folder = modules / source["module"]
        if folder.is_dir() and tree_hash(folder) != source.get("sha256"):
            problems.append(f"{source['module']} differs from the lock checksum")
        license_file = SKILL_DIR / "licenses" / f"{source['module']}.txt"
        if not license_file.is_file():
            problems.append(f"{source['module']} has no license file")
        elif file_hash(license_file) != source.get("license_sha256"):
            problems.append(f"{source['module']} license differs from the lock checksum")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--update", action="store_true")
    mode.add_argument("--record", action="store_true")
    args = parser.parse_args()
    lock = load_lock()

    if args.check:
        problems = check(lock)
        for problem in problems:
            print(f"ERROR {problem}")
        print("Vendored content matches the lock" if not problems else "Check failed")
        return 1 if problems else 0

    if args.record:
        for source in lock["sources"]:
            source["sha256"] = tree_hash(SKILL_DIR / "modules" / source["module"])
            source["license_sha256"] = file_hash(SKILL_DIR / "licenses" / f"{source['module']}.txt")
        save_lock(lock)
        print("Checksums recorded")
        return 0

    with tempfile.TemporaryDirectory() as tmp:
        # Fetch and stage everything first, so a failure leaves the working tree unchanged.
        work, staging = Path(tmp) / "repos", Path(tmp) / "staging"
        for source in lock["sources"]:
            stage(source, checkout(source, work, args.update), staging)
        publish(lock["sources"], staging)
        for source in lock["sources"]:
            print(f"Vendored {source['module']} at {source['commit'][:12]}")
    save_lock(lock)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SyncError as error:
        print(f"ERROR {error}", file=sys.stderr)
        sys.exit(1)
