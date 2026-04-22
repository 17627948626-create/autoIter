from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parent.parent
PYTHON = sys.executable
LEGACY_PRODUCT_NAME = "\u4e91\u95f4\u5c0f\u6811"


def tool_env() -> dict[str, str]:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(REPO_ROOT) if not existing else f"{REPO_ROOT}{os.pathsep}{existing}"
    return env


def run_bootstrap(target: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [PYTHON, str(REPO_ROOT / "scripts" / "bootstrap-existing-repo.py"), "--target", str(target)],
        text=True,
        capture_output=True,
        env=tool_env(),
        cwd=REPO_ROOT,
    )


def run_cli(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [PYTHON, "-m", "autoiter.cli", *args],
        text=True,
        capture_output=True,
        cwd=repo,
        env=tool_env(),
    )


def init_git_repo(repo: Path) -> None:
    (repo / "README.md").write_text("# Demo Repo\n", encoding="utf-8")
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True, text=True)
    subprocess.run(["git", "config", "user.name", "AutoIter Test"], cwd=repo, check=True, capture_output=True, text=True)
    subprocess.run(["git", "config", "user.email", "autoiter-test@example.com"], cwd=repo, check=True, capture_output=True, text=True)
    subprocess.run(["git", "add", "README.md"], cwd=repo, check=True, capture_output=True, text=True)
    subprocess.run(["git", "commit", "-m", "initial"], cwd=repo, check=True, capture_output=True, text=True)


def read_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def assert_ok(result: subprocess.CompletedProcess[str]) -> None:
    assert result.returncode == 0, f"stdout={result.stdout}\nstderr={result.stderr}"


def test_bootstrap_existing_repo_creates_generic_scaffold() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        init_git_repo(repo)

        result = run_bootstrap(repo)
        assert_ok(result)

        required_paths = [
            repo / ".autoiter" / "config" / "system.yml",
            repo / ".autoiter" / "config" / "context.yml",
            repo / ".autoiter" / "config" / "reviews.yml",
            repo / ".autoiter" / "config" / "executors.yml",
            repo / ".autoiter" / "runtime" / "queue.yml",
            repo / "scripts" / "autoiter",
        ]
        for path in required_paths:
            assert path.exists(), f"missing scaffold path: {path}"

        context_text = (repo / ".autoiter" / "config" / "context.yml").read_text(encoding="utf-8")
        assert LEGACY_PRODUCT_NAME not in context_text
        assert "tree" not in context_text.lower()


def test_new_task_creates_task_file_and_queue_entry() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        init_git_repo(repo)
        assert_ok(run_bootstrap(repo))

        result = run_cli(repo, "new-task", "--title", "Add login flow", "--type", "code", "--priority", "P1", "--executor", "mock-local")
        assert_ok(result)

        task = read_yaml(repo / ".autoiter" / "tasks" / "TASK-0001" / "task.yml")
        queue = read_yaml(repo / ".autoiter" / "runtime" / "queue.yml")
        assert task["status"] == "queued"
        assert task["executor"] == "mock-local"
        assert queue["queue"][0]["task_id"] == "TASK-0001"


def test_tick_with_mock_local_creates_worktree_and_review_artifacts() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        init_git_repo(repo)
        assert_ok(run_bootstrap(repo))
        assert_ok(run_cli(repo, "new-task", "--title", "Add login flow", "--type", "code", "--priority", "P1", "--executor", "mock-local"))

        tick = run_cli(repo, "tick")
        assert_ok(tick)

        task = read_yaml(repo / ".autoiter" / "tasks" / "TASK-0001" / "task.yml")
        assert task["status"] == "reviewing"
        assert (repo / ".autoiter" / "worktrees" / "TASK-0001").exists()
        assert (repo / ".autoiter" / "artifacts" / "TASK-0001" / "builder.result.json").exists()
        assert (repo / ".autoiter" / "tasks" / "TASK-0001" / "verify.json").exists()


def test_passed_reviews_then_tick_auto_finalizes_task() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        init_git_repo(repo)
        assert_ok(run_bootstrap(repo))
        assert_ok(run_cli(repo, "new-task", "--title", "Add login flow", "--type", "code", "--priority", "P1", "--executor", "mock-local"))
        assert_ok(run_cli(repo, "tick"))

        for review in ["scope", "technical", "product"]:
            result = run_cli(repo, "mark-review-complete", "--task-id", "TASK-0001", "--review", review, "--decision", "pass")
            assert_ok(result)

        finalize = run_cli(repo, "tick")
        assert_ok(finalize)

        task = read_yaml(repo / ".autoiter" / "tasks" / "TASK-0001" / "task.yml")
        queue = read_yaml(repo / ".autoiter" / "runtime" / "queue.yml")
        assert task["status"] == "done"
        assert queue["queue"] == []
        assert (repo / ".autoiter" / "tasks" / "TASK-0001" / "reviews" / "gate.decision.json").exists()
        assert (repo / ".autoiter" / "tasks" / "TASK-0001" / "reviews" / "final.arbiter.json").exists()


def test_preview_executor_renders_codex_reference_command() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        init_git_repo(repo)
        assert_ok(run_bootstrap(repo))
        assert_ok(run_cli(repo, "new-task", "--title", "Add login flow", "--type", "code", "--priority", "P1", "--executor", "codex"))

        preview = run_cli(repo, "preview-executor", "--task-id", "TASK-0001")
        assert_ok(preview)
        payload = json.loads(preview.stdout)
        assert payload["executor"] == "codex"
        assert "codex exec" in payload["command"]


def test_tick_without_queued_tasks_records_audit_step() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        init_git_repo(repo)
        assert_ok(run_bootstrap(repo))

        tick = run_cli(repo, "tick")
        assert_ok(tick)

        payload = json.loads((repo / ".autoiter" / "runtime" / "tick.json").read_text(encoding="utf-8"))
        assert payload["next_step"] == "audit"
