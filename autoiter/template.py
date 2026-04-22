from __future__ import annotations

import shutil
from pathlib import Path

from .io import ensure_dir


def template_root() -> Path:
    packaged = Path(__file__).resolve().parent / "data" / "template"
    if packaged.exists():
        return packaged
    return Path(__file__).resolve().parent.parent / "template"


def copy_template_tree(target: Path) -> list[Path]:
    copied: list[Path] = []
    root = template_root()
    for source in sorted(root.rglob("*")):
        relative = source.relative_to(root)
        destination = target / relative
        if source.is_dir():
            ensure_dir(destination)
            continue
        ensure_dir(destination.parent)
        shutil.copy2(source, destination)
        copied.append(destination)
    return copied


def ensure_target_gitignore(target: Path) -> None:
    gitignore = target / ".gitignore"
    required_lines = [
        "",
        "# autoIter",
        ".autoiter/worktrees/",
        ".autoiter/runtime/tick.json",
    ]
    if gitignore.exists():
        content = gitignore.read_text(encoding="utf-8")
    else:
        content = ""
    missing = [line for line in required_lines if line and line not in content]
    if not missing:
        return
    prefix = "" if not content or content.endswith("\n") else "\n"
    gitignore.write_text(content + prefix + "\n".join(required_lines) + "\n", encoding="utf-8")
