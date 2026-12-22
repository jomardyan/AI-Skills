#!/usr/bin/env python3
"""Install universal-skill for local AI coding agents. Standard library only.

Examples
  python scripts/install.py                                  User scope, Claude Code and .agents
  python scripts/install.py --target claude                  Claude Code only
  python scripts/install.py --scope project --project ../app --agents-md
  python scripts/install.py --dry-run
  python scripts/install.py --uninstall
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
NAME = "universal-skill"
SOURCE = ROOT / "skills" / NAME
MARKER = ".installed-from-ai-skills"
BEGIN = "<!-- universal-skill:begin -->"
END = "<!-- universal-skill:end -->"

# Folder that holds skills, relative to the home folder or the project folder.
TARGETS = {
    "claude": ".claude/skills",
    "agents": ".agents/skills",
    "kiro": ".kiro/skills",
    "continue": ".continue/skills",
}


class InstallError(RuntimeError):
    pass


def content_hash(folder: Path) -> str:
    """Hash an installed copy without the marker file. Links are hashed, never followed."""
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*"), key=lambda p: p.relative_to(folder).as_posix()):
        relative = path.relative_to(folder)
        if {MARKER, "__pycache__", ".DS_Store"}.intersection(relative.parts):
            continue
        if path.is_symlink():
            data = b"link " + os.readlink(path).encode("utf-8", "surrogateescape")
        elif path.is_file():
            data = path.read_bytes()
        else:
            continue
        digest.update(relative.as_posix().encode("utf-8", "surrogateescape") + b"\0")
        digest.update(hashlib.sha256(data).digest())
    return digest.hexdigest()


def is_ours(dest: Path) -> bool:
    if dest.is_symlink():
        return dest.resolve() == SOURCE.resolve()
    return (dest / MARKER).is_file()


def is_modified(dest: Path) -> bool:
    if dest.is_symlink():
        return False
    return (dest / MARKER).read_text(encoding="utf-8").split()[-1:] != [content_hash(dest)]


def contains_repository(dest: Path) -> bool:
    if dest.is_symlink():
        return False
    resolved = dest.resolve()
    return resolved == ROOT or resolved in SOURCE.resolve().parents


def backup(source: Path, dest: Path, dry_run: bool) -> None:
    """Move source to the backup folder. dest is the install location it came from."""
    # Backups live outside the skills folder, so agents do not load them as skills.
    folder = dest.parent.parent / "skills-backup"
    saved = folder / f"{dest.name}-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}-{time.time_ns() % 1000000}"
    print(f"  back up {dest} to {saved}")
    if not dry_run:
        folder.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(saved))


def remove(dest: Path) -> None:
    if dest.is_symlink() or dest.is_file():
        dest.unlink()
    else:
        shutil.rmtree(dest)


def build_copy(staged: Path, link: bool) -> None:
    if link:
        try:
            staged.symlink_to(SOURCE, target_is_directory=True)
        except OSError as error:
            raise InstallError(f"Cannot create a link ({error}). Run again without --link.") from error
        return
    shutil.copytree(SOURCE, staged, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    note = f"Managed by scripts/install.py in jomardyan/AI-Skills. Content hash {content_hash(staged)}\n"
    (staged / MARKER).write_text(note, encoding="utf-8")


def install(dest: Path, link: bool, force: bool, dry_run: bool) -> None:
    exists = dest.exists() or dest.is_symlink()
    if exists and dest.resolve() == SOURCE.resolve() and (link or not dest.is_symlink()):
        print(f"  {dest} already points to this repository")
        return
    if exists and contains_repository(dest):
        raise InstallError(f"{dest} holds this repository. Clone the repository somewhere else first.")
    if exists and not is_ours(dest) and not force:
        raise InstallError(f"{dest} exists and was not installed by this script. Use --force to back it up.")
    keep = exists and (not is_ours(dest) or is_modified(dest))

    print(f"  {'link' if link else 'copy'} to {dest}")
    if dry_run:
        if keep:
            backup(dest, dest, dry_run)
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    # The work folder is inside the skills folder, so every rename stays on one filesystem.
    work = Path(tempfile.mkdtemp(prefix=".universal-skill-", dir=dest.parent))
    previous = work / "previous"
    cleanup = True
    try:
        build_copy(work / NAME, link)
        if exists:
            os.rename(dest, previous)
        try:
            os.replace(work / NAME, dest)
        except BaseException:
            if exists:
                os.rename(previous, dest)
            raise
        if keep:
            cleanup = False  # Never delete the old files before the backup succeeds.
            backup(previous, dest, dry_run)
            cleanup = True
    finally:
        if cleanup:
            shutil.rmtree(work, ignore_errors=True)
        else:
            print(f"  previous files are still in {previous}")


def uninstall(dest: Path, dry_run: bool) -> None:
    if not (dest.exists() or dest.is_symlink()):
        print(f"  nothing at {dest}")
        return
    if contains_repository(dest) or not is_ours(dest):
        print(f"  keep {dest}, this script did not install it")
        return
    if is_modified(dest):
        backup(dest, dest, dry_run)
        return
    print(f"  remove {dest}")
    if not dry_run:
        remove(dest)


def marker_lines(lines: list) -> tuple:
    """Return the positions of the block markers. Markers count only on a line of their own."""
    bare = [line.lstrip("\ufeff").strip() for line in lines]
    starts = [i for i, line in enumerate(bare) if line == BEGIN]
    ends = [i for i, line in enumerate(bare) if line == END]
    if not starts and not ends:
        return None, None
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        raise InstallError("AGENTS.md has a damaged universal-skill block. Fix it by hand.")
    return starts[0], ends[0]


def read_agents_md(project: Path) -> str:
    path = project / "AGENTS.md"
    if path.is_symlink() and project.resolve() not in path.resolve().parents:
        raise InstallError(f"{path} links outside the project, to {path.resolve()}. Edit it by hand.")
    if not path.is_file():
        return ""
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as error:
        raise InstallError(f"{path} is not UTF-8. Convert it and run again.") from error
    marker_lines(text.splitlines())
    return text


def write_atomic(path: Path, data: bytes) -> None:
    """Replace a file in one step, so a failed write cannot truncate it."""
    target = path.resolve()
    handle, temporary = tempfile.mkstemp(prefix=".agents-", dir=target.parent)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
        if target.exists():
            shutil.copymode(target, temporary)
        else:
            os.chmod(temporary, 0o644)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def agents_md(project: Path, names: list, remove_block: bool, dry_run: bool) -> None:
    path = project / "AGENTS.md"
    original = read_agents_md(project)
    bom = "\ufeff" if original.startswith("\ufeff") else ""
    old = original[len(bom):]
    lines = old.splitlines(keepends=True)
    start, end = marker_lines(lines)
    newline = "\r\n" if "\r\n" in old else "\n"

    if remove_block:
        if start is None:
            return
        # Keep the block while it still points at an installed copy that stays.
        block = "".join(lines[start:end + 1])
        for target, folder in TARGETS.items():
            skill = f"{folder}/{NAME}/SKILL.md"
            if skill in block and target not in names and (project / skill).is_file():
                return
        before = "".join(lines[:start]).rstrip("\r\n")
        after = "".join(lines[end + 1:]).lstrip("\r\n")
        kept = [part for part in (before, after.rstrip("\r\n")) if part]
        new = (newline * 2).join(kept) + (newline if kept else "")
    else:
        preferred = "agents" if "agents" in names else names[0]
        snippet = (ROOT / "adapters" / "agents-snippet.md").read_text(encoding="utf-8")
        snippet = snippet.replace("{skill_path}", f"{TARGETS[preferred]}/{NAME}/SKILL.md").strip()
        block = newline.join([BEGIN, *snippet.splitlines(), END]) + newline
        if start is None:
            head = old.rstrip("\r\n")
            new = f"{head}{newline * 2}{block}" if head else block
        else:
            new = "".join(lines[:start]) + block + "".join(lines[end + 1:])

    if new == old:
        return
    print(f"  {'remove block from' if remove_block else 'update'} {path}")
    if dry_run:
        return
    if not new and not path.is_symlink():
        path.unlink()
    else:
        write_atomic(path, (bom + new).encode("utf-8"))


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scope", choices=["user", "project"], default="user")
    parser.add_argument("--project", type=Path, help="Project folder, required for project scope")
    parser.add_argument("--target", action="append", choices=[*TARGETS, "all"], help="Repeatable. Default claude and agents")
    parser.add_argument("--link", action="store_true", help="Symlink instead of copy")
    parser.add_argument("--force", action="store_true", help="Back up and replace a folder this script did not create")
    parser.add_argument("--agents-md", action="store_true", help="Add a pointer block to the project AGENTS.md")
    parser.add_argument("--uninstall", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    if args.scope == "project":
        if not args.project or not args.project.is_dir():
            parser.error("--scope project needs --project with an existing folder")
        base = args.project.resolve()
        if base == ROOT or ROOT in base.parents:
            parser.error("This repository already loads the skill through its own links. Choose another project.")
    else:
        if args.agents_md:
            parser.error("--agents-md works with --scope project only")
        base = Path.home()

    chosen = args.target or ["claude", "agents"]
    names = list(TARGETS) if "all" in chosen else list(dict.fromkeys(chosen))
    if not (SOURCE / "SKILL.md").is_file():
        print(f"ERROR {SOURCE} has no SKILL.md", file=sys.stderr)
        return 1

    edit_agents = args.scope == "project" and (args.agents_md or args.uninstall)
    try:
        if edit_agents:
            try:
                read_agents_md(base)  # Fail before any target changes.
            except InstallError as error:
                if not args.uninstall:
                    raise
                # An unreadable AGENTS.md must not block removal of the skill copies.
                edit_agents = False
                print(f"  WARNING {error} Remove any universal-skill block by hand.")
        for name in names:
            dest = base / TARGETS[name] / NAME
            if args.uninstall:
                uninstall(dest, args.dry_run)
            else:
                install(dest, args.link, args.force, args.dry_run)
        if edit_agents:
            agents_md(base, names, args.uninstall, args.dry_run)
    except (InstallError, OSError) as error:
        print(f"ERROR {error}", file=sys.stderr)
        return 1
    print("Dry run, nothing changed" if args.dry_run else "Done. Restart your agent to load the change.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
