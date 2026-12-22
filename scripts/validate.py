#!/usr/bin/env python3
"""Validate the skill, manifests and docs. Standard library only. Exit code 1 on any error."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_upstream  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NAME = "universal-skill"
SKILL = ROOT / "skills" / NAME
ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
# Upstream defects, kept unchanged on purpose. The router tells agents where the files are.
KNOWN_BROKEN = {
    ("modules/react-best-practices/REFERENCE.md", "./async-defer-await.md"),
    ("modules/react-best-practices/REFERENCE.md", "./async-cheap-condition-before-await.md"),
    ("modules/react-best-practices/REFERENCE.md", "./server-hoist-static-io.md"),
}
SKIP_DIRS = {".git", "dist", "node_modules", ".venv", "venv", ".superpowers", "__pycache__"}
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^```.*?^```", re.M | re.S)


def frontmatter(text: str) -> dict:
    """Read the flat YAML subset the router uses. Nested metadata keys are returned as a dict."""
    match = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise ValueError("SKILL.md has no frontmatter")
    data: dict = {}
    parent = None
    for line in match.group(1).splitlines():
        if not line.strip():
            continue
        nested = line.startswith("  ")
        key, sep, value = line.strip().partition(":")
        if not sep:
            raise ValueError(f"Unsupported frontmatter line: {line}")
        value = value.strip()
        if nested:
            data[parent][key] = value.strip('"')
        elif not value:
            parent = key
            data[key] = {}
        else:
            if not value.startswith('"') and (": " in value or " #" in value):
                raise ValueError(f"Frontmatter value for {key} must be quoted to stay valid YAML")
            data[key] = value.strip('"')
    return data


def check_skill(errors: list) -> str:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    meta = frontmatter(text)
    unknown = set(meta) - ALLOWED_KEYS
    if unknown:
        errors.append(f"Frontmatter keys not accepted by claude.ai upload: {sorted(unknown)}")
    if meta.get("name") != NAME:
        errors.append("Skill name must equal the folder name")
    description = meta.get("description", "")
    if not 0 < len(description) <= 1024:
        errors.append(f"Description length {len(description)} is outside 1 to 1024")
    if "<" in description or ">" in description:
        errors.append("Description must not contain angle brackets")
    if len(meta.get("compatibility", "")) > 500:
        errors.append("compatibility is longer than 500 characters")
    if len(text.splitlines()) > 500:
        errors.append("SKILL.md is longer than 500 lines")

    files = [p for p in SKILL.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    entries = [p for p in files if p.name.lower() == "skill.md"]
    if len(entries) != 1:
        errors.append(f"Expected exactly one SKILL.md, found {len(entries)}")
    if len(files) > 500:
        errors.append(f"{len(files)} files exceed the 500 file upload limit")
    if sum(p.stat().st_size for p in files) > 30_000_000:
        errors.append("Skill is larger than 30 MB")
    if any(p.is_symlink() for p in SKILL.rglob("*")):
        errors.append("The skill folder must not contain symlinks")
    return meta.get("metadata", {}).get("version", "")


def check_links(errors: list) -> None:
    for path in ROOT.rglob("*.md"):
        if SKIP_DIRS.intersection(path.relative_to(ROOT).parts):
            continue
        text = FENCE.sub("", path.read_text(encoding="utf-8"))
        for link in LINK.findall(text):
            if link.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = unquote(link.split("#")[0])
            if (path.parent / target).exists():
                continue
            if path.is_relative_to(SKILL) and (path.relative_to(SKILL).as_posix(), link) in KNOWN_BROKEN:
                continue
            errors.append(f"Broken link in {path.relative_to(ROOT).as_posix()} to {link}")


def check_versions(errors: list, version: str) -> None:
    def read(name: str) -> dict:
        return json.loads((ROOT / name).read_text(encoding="utf-8"))

    plugin = read(".claude-plugin/plugin.json")
    market = read(".claude-plugin/marketplace.json")
    found = {
        "plugin.json": plugin.get("version"),
        "marketplace.json": market["plugins"][0].get("version"),
    }
    changelog = re.search(r"^## (\d+\.\d+\.\d+)", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    found["CHANGELOG.md"] = changelog.group(1) if changelog else None
    for name, value in found.items():
        if value != version:
            errors.append(f"{name} version {value} does not match SKILL.md version {version}")
    if plugin["name"] != NAME or market["plugins"][0]["name"] != NAME:
        errors.append("Plugin name must equal the skill name")


def check_style(errors: list) -> None:
    """Authored files use plain punctuation. Vendored upstream files are left as published."""
    vendored = (SKILL / "modules", SKILL / "licenses")
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(ROOT).parts
        if SKIP_DIRS.intersection(relative):
            continue
        if any(path.is_relative_to(folder) for folder in vendored) or path.name == "LICENSE":
            continue
        if path.suffix not in {".md", ".py", ".json", ".yml", ""}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if "\u2014" in text or "\u2013" in text:
            errors.append(f"Em or en dash in {path.relative_to(ROOT).as_posix()}")


def check_workflows(errors: list) -> None:
    """Catch the common YAML mistake of a one-line run value that contains a colon or comment sign."""
    for path in (ROOT / ".github" / "workflows").glob("*.yml"):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            match = re.match(r"\s*(?:- )?run:\s+(?![|>'\"])(.*)", line)
            if match and (": " in match.group(1) or " #" in match.group(1)):
                errors.append(f"Invalid YAML in {path.name} line {number}, use a block for this run command")


def main() -> int:
    errors: list = []
    try:
        version = check_skill(errors)
        errors.extend(sync_upstream.check(sync_upstream.load_lock()))
        check_versions(errors, version)
        check_links(errors)
        check_workflows(errors)
        check_style(errors)
    except (OSError, ValueError, KeyError) as error:
        errors.append(str(error))
    for error in errors:
        print(f"ERROR {error}")
    print("Validation passed" if not errors else f"Validation failed with {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
