#!/usr/bin/env python3
"""Build dist/universal-skill.zip for upload to claude.ai, ChatGPT and other skill uploaders.

The archive holds one top-level folder named after the skill. Output is reproducible.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "universal-skill"
SOURCE = ROOT / "skills" / NAME
SKIP = {"__pycache__", ".DS_Store", ".installed-from-ai-skills"}


def build(output: Path) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(
        (p for p in SOURCE.rglob("*") if p.is_file() and not SKIP.intersection(p.relative_to(SOURCE).parts)),
        key=lambda p: p.relative_to(SOURCE).as_posix(),
    )
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            info = zipfile.ZipInfo(f"{NAME}/{path.relative_to(SOURCE).as_posix()}", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            mode = 0o755 if path.suffix == ".sh" else 0o644
            info.external_attr = (0o100000 | mode) << 16
            archive.writestr(info, path.read_bytes())
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / f"{NAME}.zip")
    args = parser.parse_args()
    output = build(args.output)
    print(f"Built {output}")
    print(f"sha256 {hashlib.sha256(output.read_bytes()).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
