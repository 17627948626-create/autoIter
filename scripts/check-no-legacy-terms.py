#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = (
    "\u4e91\u95f4\u5c0f\u6811",
    "\u0048ermes",
    "\u004fmX",
    "\u4e0a\u8bc1\u6307\u6570",
)
SKIP_PARTS = {".git", "__pycache__", ".pytest_cache", "build", "dist"}
ALLOWED_SUFFIXES = {".py", ".md", ".html", ".yml", ".yaml", ".json", ".toml", ".txt", ".gitignore", ".cfg"}


def should_scan(path: Path) -> bool:
    if any(part in SKIP_PARTS for part in path.parts):
        return False
    if path.is_dir():
        return False
    if path.name in {"LICENSE"}:
        return True
    return path.suffix in ALLOWED_SUFFIXES


def main() -> int:
    failures: list[str] = []
    for path in ROOT.rglob("*"):
        if not should_scan(path):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for term in FORBIDDEN:
            if term in text:
                failures.append(f"{path.relative_to(ROOT)}: {term}")
    if failures:
        print("\n".join(failures))
        return 1
    print("No legacy product-specific terms found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
