from __future__ import annotations

TASK_TYPES = ("code", "spec", "docs", "asset", "governance", "maintenance")
STATUS_FLOW = (
    "queued",
    "claimed",
    "running",
    "reviewing",
    "review_conflict",
    "fixing",
    "ready_to_finalize",
    "done",
    "blocked",
    "archived",
    "audit",
)
PRIORITY_ORDER = {"P1": 0, "P2": 1, "P3": 2}
REVIEW_MATRIX = {
    "code": ["scope", "technical", "product"],
    "spec": ["scope", "technical", "product"],
    "docs": ["scope", "technical", "product"],
    "asset": ["scope", "technical", "product", "asset"],
    "governance": ["scope", "technical"],
    "maintenance": ["scope", "technical"],
}
REVIEW_FILE_MAP = {
    "scope": "scope.review.json",
    "technical": "technical.review.json",
    "product": "product.review.json",
    "asset": "asset.review.json",
}
DEFAULT_SYSTEM_CONFIG = {
    "project": {"default_branch": "main"},
    "execution": {"auto_finalize": True, "require_worktree": True, "default_executor": "mock-local"},
    "task_types": list(TASK_TYPES),
    "status_flow": list(STATUS_FLOW),
}
DEFAULT_CONTEXT_CONFIG = {
    "project": {
        "name": "your-project",
        "summary_path": "PROJECT.md",
        "architecture_path": "docs/ARCHITECTURE.md",
        "rules_path": "docs/RULES.md",
    }
}
DEFAULT_REVIEWS_CONFIG = {"required_reviews": REVIEW_MATRIX}
DEFAULT_EXECUTORS_CONFIG = {
    "default_executor": "mock-local",
    "executors": {
        "mock-local": {
            "kind": "mock-local",
            "description": "本地模拟执行器，用于模板验证与测试闭环。",
            "command": "python -m autoiter.cli mock-runner --task-id {task_id}",
        },
        "codex": {
            "kind": "codex",
            "description": "Codex 参考执行器。仓库只渲染命令与输入包，不把 Codex 写死进内核。",
            "command": "codex exec --cwd {worktree} --json --input-file {packet}",
        },
    },
}
