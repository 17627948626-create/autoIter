from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .constants import TASK_TYPES
from .template import copy_template_tree, ensure_target_gitignore
from .workspace import AutoIterWorkspace


def bootstrap_existing_repo(target: Path) -> dict[str, object]:
    if not target.exists():
        raise RuntimeError(f"目标目录不存在：{target}")
    if not (target / ".git").exists():
        raise RuntimeError(f"目标目录不是 git 仓库：{target}")
    copied = copy_template_tree(target)
    ensure_target_gitignore(target)
    workspace = AutoIterWorkspace(target)
    workspace.ensure_initialized()
    return {"target": str(target), "copied_files": [str(path.relative_to(target)) for path in copied]}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="autoIter 通用自主开发系统 CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    new_task = subparsers.add_parser("new-task", help="创建新任务并加入队列")
    new_task.add_argument("--title", required=True)
    new_task.add_argument("--type", required=True, choices=TASK_TYPES)
    new_task.add_argument("--priority", default="P2", choices=["P1", "P2", "P3"])
    new_task.add_argument("--executor", default="mock-local", choices=["mock-local", "codex"])

    tick = subparsers.add_parser("tick", help="推进一次调度循环")
    tick.add_argument("--json", action="store_true")

    mark_review = subparsers.add_parser("mark-review-complete", help="标记 review 已完成")
    mark_review.add_argument("--task-id", required=True)
    mark_review.add_argument("--review", required=True, choices=["scope", "technical", "product", "asset"])
    mark_review.add_argument("--decision", required=True, choices=["pass", "fail"])

    preview = subparsers.add_parser("preview-executor", help="预览任务执行器命令")
    preview.add_argument("--task-id", required=True)

    bootstrap = subparsers.add_parser("bootstrap-existing-repo", help="为现有仓库注入 autoIter 骨架")
    bootstrap.add_argument("--target", required=True)

    subparsers.add_parser("mock-runner", help="保留给 mock-local 参考命令的占位入口").add_argument("--task-id", required=True)
    return parser


def emit_json(payload: dict[str, object]) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "bootstrap-existing-repo":
        return emit_json(bootstrap_existing_repo(Path(args.target).resolve()))

    if args.command == "mock-runner":
        return emit_json({"task_id": args.task_id, "status": "noop"})

    workspace = AutoIterWorkspace(Path.cwd())
    workspace.ensure_initialized()

    if args.command == "new-task":
        payload = workspace.create_task(title=args.title, task_type=args.type, priority=args.priority, executor=args.executor)
        return emit_json(payload)
    if args.command == "tick":
        return emit_json(workspace.tick())
    if args.command == "mark-review-complete":
        return emit_json(workspace.mark_review_complete(task_id=args.task_id, review=args.review, decision=args.decision))
    if args.command == "preview-executor":
        return emit_json(workspace.render_executor_command(workspace.load_task(args.task_id)))

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
