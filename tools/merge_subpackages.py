#!/usr/bin/env python3
"""Merge a main wxapkg extraction with one or more subpackage extractions.

A WeChat mini-program above ~2MB is split into a main package plus subpackages.
Each subpackage extracts with its own root (e.g. "pages/..." duplicated under a
"subpkg_a/..." prefix). This tool overlays each subpackage directory on top of
the main one so you end up with a single tree you can grep.

Usage:
    python3 merge_subpackages.py MAIN_DIR SUB_DIR [SUB_DIR ...] -o OUT_DIR
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


def overlay(src: Path, dst: Path) -> int:
    count = 0
    for f in src.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(src)
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if target.read_bytes() != f.read_bytes():
                print(f"conflict: {rel} differs between packages", file=sys.stderr)
            continue
        shutil.copy2(f, target)
        count += 1
    return count


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("main", type=Path, help="main package extraction dir")
    ap.add_argument("subs", type=Path, nargs="+", help="subpackage dirs")
    ap.add_argument("-o", "--outdir", type=Path, required=True)
    args = ap.parse_args()

    if args.outdir.exists():
        sys.exit(f"{args.outdir} already exists; pick a fresh path")

    n = overlay(args.main, args.outdir)
    print(f"copied {n} files from {args.main}")
    for sub in args.subs:
        n = overlay(sub, args.outdir)
        print(f"copied {n} files from {sub}")
    print(f"merged tree -> {args.outdir}")


if __name__ == "__main__":
    main()
