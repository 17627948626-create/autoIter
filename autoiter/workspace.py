from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .constants import (
    DEFAULT_CONTEXT_CONFIG,
    DEFAULT_EXECUTORS_CONFIG,
    DEFAULT_REVIEWS_CONFIG,
    DEFAULT_SYSTEM_CONFIG,
    PRIORITY_ORDER,
    REVIEW_FILE_MAP,
)
from .io import append_text, ensure_dir, read_yaml, write_json, write_yaml


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@dataclass
class WorkspacePaths:
    root: Path
    autoiter: Path
    config: Path
    tasks: Path
    artifacts: Path
    runtime: Path
    worktrees: Path
    queue_file: Path
    tick_file: Path


class AutoIterWorkspace:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.paths = WorkspacePaths(
            root=self.root,
            autoiter=self.root / ".autoiter",
            config=self.root / ".autoiter" / "config",
            tasks=self.root / ".autoiter" / "tasks",
            artifacts=self.root / ".autoiter" / "artifacts",
            runtime=self.root / ".autoiter" / "runtime",
            worktrees=self.root / ".autoiter" / "worktrees",
            queue_file=self.root / ".autoiter" / "runtime" / "queue.yml",
            tick_file=self.root / ".autoiter" / "runtime" / "tick.json",
        )

    def ensure_initialized(self) -> None:
        if not (self.root / ".git").exists():
            raise RuntimeError(f"{self.root} 不是 git 仓库，无法初始化 autoIter 工作流。")
        for path in [self.paths.autoiter, self.paths.config, self.paths.tasks, self.paths.artifacts, self.paths.runtime, self.paths.worktrees]:
            ensure_dir(path)
        if not (self.paths.config / "system.yml").exists():
            write_yaml(self.paths.config / "system.yml", DEFAULT_SYSTEM_CONFIG)
        if not (self.paths.config / "context.yml").exists():
            write_yaml(self.paths.config / "context.yml", DEFAULT_CONTEXT_CONFIG)
        if not (self.paths.config / "reviews.yml").exists():
            write_yaml(self.paths.config / "reviews.yml", DEFAULT_REVIEWS_CONFIG)
        if not (self.paths.config / "executors.yml").exists():
            write_yaml(self.paths.config / "executors.yml", DEFAULT_EXECUTORS_CONFIG)
        if not self.paths.queue_file.exists():
            write_yaml(self.paths.queue_file, {"queue": []})

    def load_system(self) -> dict[str, Any]:
        return read_yaml(self.paths.config / "system.yml", DEFAULT_SYSTEM_CONFIG)

    def load_reviews_config(self) -> dict[str, Any]:
        return read_yaml(self.paths.config / "reviews.yml", DEFAULT_REVIEWS_CONFIG)

    def load_executor_config(self) -> dict[str, Any]:
        return read_yaml(self.paths.config / "executors.yml", DEFAULT_EXECUTORS_CONFIG)

    def load_queue(self) -> dict[str, Any]:
        return read_yaml(self.paths.queue_file, {"queue": []})

    def save_queue(self, payload: dict[str, Any]) -> None:
        write_yaml(self.paths.queue_file, payload)

    def task_dir(self, task_id: str) -> Path:
        return self.paths.tasks / task_id

    def task_artifact_dir(self, task_id: str) -> Path:
        return self.paths.artifacts / task_id

    def task_reviews_dir(self, task_id: str) -> Path:
        return self.task_dir(task_id) / "reviews"

    def task_file(self, task_id: str) -> Path:
        return self.task_dir(task_id) / "task.yml"

    def load_task(self, task_id: str) -> dict[str, Any]:
        payload = read_yaml(self.task_file(task_id), None)
        if payload is None:
            raise RuntimeError(f"任务 {task_id} 不存在。")
        return payload

    def save_task(self, payload: dict[str, Any]) -> None:
        write_yaml(self.task_file(payload["task_id"]), payload)

    def next_task_id(self) -> str:
        existing = sorted(path.name for path in self.paths.tasks.iterdir() if path.is_dir() and path.name.startswith("TASK-"))
        if not existing:
            return "TASK-0001"
        highest = max(int(name.split("-")[1]) for name in existing)
        return f"TASK-{highest + 1:04d}"

    def create_task(self, *, title: str, task_type: str, priority: str, executor: str) -> dict[str, Any]:
        self.ensure_initialized()
        task_id = self.next_task_id()
        reviews_required = self.load_reviews_config()["required_reviews"][task_type]
        payload = {
            "task_id": task_id,
            "title": title,
            "type": task_type,
            "priority": priority,
            "executor": executor,
            "status": "queued",
            "created_at": now_iso(),
            "branch": f"autoiter/{task_id}",
            "worktree_path": str((self.paths.worktrees / task_id).relative_to(self.root)),
            "reviews_required": reviews_required,
            "reviews": {review: "pending" for review in reviews_required},
        }
        ensure_dir(self.task_dir(task_id))
        ensure_dir(self.task_reviews_dir(task_id))
        ensure_dir(self.task_artifact_dir(task_id))
        self.save_task(payload)
        (self.task_dir(task_id) / "plan.md").write_text(f"# {task_id} Plan\n\n- 待执行。\n", encoding="utf-8")
        (self.task_dir(task_id) / "delivery.md").write_text(f"# {task_id} Delivery\n\n- 尚未产出交付说明。\n", encoding="utf-8")
        queue = self.load_queue()
        queue.setdefault("queue", []).append(
            {
                "task_id": task_id,
                "title": title,
                "type": task_type,
                "priority": priority,
                "executor": executor,
                "status": "queued",
                "created_at": payload["created_at"],
            }
        )
        self.save_queue(queue)
        return payload

    def update_queue_status(self, task_id: str, status: str) -> None:
        queue = self.load_queue()
        for entry in queue.get("queue", []):
            if entry["task_id"] == task_id:
                entry["status"] = status
        self.save_queue(queue)

    def remove_from_queue(self, task_id: str) -> None:
        queue = self.load_queue()
        queue["queue"] = [entry for entry in queue.get("queue", []) if entry["task_id"] != task_id]
        self.save_queue(queue)

    def select_next_queued_task(self) -> dict[str, Any] | None:
        queue = self.load_queue().get("queue", [])
        candidates = [entry for entry in queue if entry["status"] in {"queued", "fixing"}]
        if not candidates:
            return None
        candidates.sort(key=lambda item: (PRIORITY_ORDER.get(item.get("priority", "P3"), 99), item.get("created_at", "")))
        return candidates[0]

    def select_ready_to_finalize(self) -> dict[str, Any] | None:
        for task_path in sorted(self.paths.tasks.glob("TASK-*")):
            task = self.load_task(task_path.name)
            if task.get("status") == "ready_to_finalize":
                return task
        return None

    def ensure_worktree(self, task: dict[str, Any]) -> Path:
        path = self.root / task["worktree_path"]
        branch = task["branch"]
        if path.exists():
            return path
        ensure_dir(path.parent)
        branch_exists = subprocess.run(
            ["git", "show-ref", "--verify", "--quiet", f"refs/heads/{branch}"],
            cwd=self.root,
            capture_output=True,
            text=True,
        ).returncode == 0
        command = ["git", "worktree", "add", str(path)]
        if not branch_exists:
            command.extend(["-b", branch])
        else:
            command.append(branch)
        subprocess.run(command, cwd=self.root, check=True, capture_output=True, text=True)
        return path

    def render_executor_command(self, task: dict[str, Any]) -> dict[str, Any]:
        executors = self.load_executor_config()["executors"]
        executor_name = task["executor"]
        executor = executors[executor_name]
        packet_path = self.task_artifact_dir(task["task_id"]) / "builder.packet.json"
        worktree = str((self.root / task["worktree_path"]).resolve())
        command = executor["command"].format(task_id=task["task_id"], worktree=worktree, packet=str(packet_path.resolve()))
        return {"executor": executor_name, "kind": executor["kind"], "command": command, "packet": str(packet_path)}

    def run_mock_local(self, task: dict[str, Any]) -> dict[str, Any]:
        self.ensure_worktree(task)
        artifact_dir = self.task_artifact_dir(task["task_id"])
        verify_path = self.task_dir(task["task_id"]) / "verify.json"
        result_payload = {
            "task_id": task["task_id"],
            "executor": task["executor"],
            "status": "completed_local",
            "summary": "Mock local executor completed a generic isolated task run.",
            "executed_at": now_iso(),
        }
        write_json(artifact_dir / "builder.result.json", result_payload)
        write_json(
            verify_path,
            {
                "task_id": task["task_id"],
                "status": "pass",
                "checks": [
                    {"name": "isolated_worktree_created", "pass": True},
                    {"name": "task_artifacts_emitted", "pass": True},
                ],
                "generated_at": now_iso(),
            },
        )
        append_text(artifact_dir / "builder.log", "mock-local executor finished\n")
        (self.task_dir(task["task_id"]) / "delivery.md").write_text(
            (
                f"# {task['task_id']} Delivery\n\n"
                "- 执行器：mock-local\n"
                "- 结果：已在独立 worktree 中完成模拟执行，并生成验证与证据文件。\n"
            ),
            encoding="utf-8",
        )
        task["status"] = "reviewing"
        task["builder"] = {"executor": task["executor"], "completed_at": now_iso()}
        self.save_task(task)
        self.update_queue_status(task["task_id"], "reviewing")
        return result_payload

    def dispatch_executor(self, task: dict[str, Any]) -> dict[str, Any]:
        command = self.render_executor_command(task)
        write_json(
            self.task_artifact_dir(task["task_id"]) / "builder.packet.json",
            {
                "task_id": task["task_id"],
                "title": task["title"],
                "type": task["type"],
                "executor": task["executor"],
                "worktree_path": task["worktree_path"],
                "context_config": ".autoiter/config/context.yml",
                "generated_at": now_iso(),
            },
        )
        task["status"] = "running"
        task["builder"] = {"executor": task["executor"], "command": command["command"], "dispatched_at": now_iso()}
        self.save_task(task)
        self.update_queue_status(task["task_id"], "running")
        return command

    def mark_review_complete(self, *, task_id: str, review: str, decision: str) -> dict[str, Any]:
        task = self.load_task(task_id)
        if review not in task["reviews_required"]:
            raise RuntimeError(f"任务 {task_id} 不需要 review={review}。")
        if review not in REVIEW_FILE_MAP:
            raise RuntimeError(f"未知 review 类型：{review}")
        task["reviews"][review] = decision
        review_payload = {
            "task_id": task_id,
            "review": review,
            "decision": decision,
            "completed_at": now_iso(),
        }
        write_json(self.task_reviews_dir(task_id) / REVIEW_FILE_MAP[review], review_payload)
        if decision != "pass":
            task["status"] = "fixing"
            self.update_queue_status(task_id, "fixing")
        elif all(task["reviews"][required] == "pass" for required in task["reviews_required"]):
            task["status"] = "ready_to_finalize"
            self.update_queue_status(task_id, "ready_to_finalize")
        self.save_task(task)
        return review_payload

    def finalize_task(self, task: dict[str, Any]) -> dict[str, Any]:
        reviews_dir = self.task_reviews_dir(task["task_id"])
        gate_payload = {
            "task_id": task["task_id"],
            "decision": "ready_to_finalize",
            "completed_reviews": task["reviews"],
            "generated_at": now_iso(),
        }
        arbiter_payload = {
            "task_id": task["task_id"],
            "action": "approve",
            "reason": "All required reviews passed and auto-finalize is enabled.",
            "generated_at": now_iso(),
        }
        write_json(reviews_dir / "gate.decision.json", gate_payload)
        write_json(reviews_dir / "final.arbiter.json", arbiter_payload)
        task["status"] = "done"
        task["finalized_at"] = now_iso()
        self.save_task(task)
        self.remove_from_queue(task["task_id"])
        worktree_path = self.root / task["worktree_path"]
        if worktree_path.exists():
            subprocess.run(["git", "worktree", "remove", "--force", str(worktree_path)], cwd=self.root, capture_output=True, text=True)
        return {"gate": gate_payload, "arbiter": arbiter_payload}

    def tick(self) -> dict[str, Any]:
        self.ensure_initialized()
        ready_task = self.select_ready_to_finalize()
        if ready_task is not None:
            outcome = self.finalize_task(ready_task)
            payload = {"task_id": ready_task["task_id"], "next_step": "finalize", "result": outcome}
            write_json(self.paths.tick_file, payload)
            return payload

        selected = self.select_next_queued_task()
        if selected is None:
            payload = {"next_step": "audit", "generated_at": now_iso(), "summary": "No queued tasks. Scheduler entered audit mode."}
            write_json(self.paths.tick_file, payload)
            return payload

        task = self.load_task(selected["task_id"])
        if task["executor"] == "mock-local":
            result = self.run_mock_local(task)
            payload = {"task_id": task["task_id"], "next_step": "review", "result": result}
        else:
            result = self.dispatch_executor(task)
            payload = {"task_id": task["task_id"], "next_step": "dispatch_builder", "result": result}
        write_json(self.paths.tick_file, payload)
        return payload
