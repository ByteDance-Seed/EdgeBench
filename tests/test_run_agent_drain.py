# Copyright (c) 2026 ByteDance Ltd. and/or its affiliates
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Exercise end-of-run draining without containers, HTTP, or real sleeping."""
from __future__ import annotations

import importlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from sforge.harness.config import SForgeConfig
from sforge.harness.task_spec import JudgeSpec, WorkSpec

runner = importlib.import_module("sforge.harness.run_agent")


@pytest.mark.parametrize(
    "judge_timeout,finish_times,expected_score,expected_wait",
    [
        (1200, [1050], 80.0, 1050),
        (1200, [600, 1230], 80.0, 1230),
        (600, [750], 80.0, 750),
        (600, [], None, 0),
        (600, [10000], None, 900),
        (1200, [10000], None, 1260),
    ],
    ids=["late", "concurrent-with-overhead", "floor", "empty", "short-stuck", "long-stuck"],
)
def test_run_agent_drain(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
    judge_timeout: int, finish_times: list[int],
    expected_score: float | None, expected_wait: int,
) -> None:
    now = 0

    def sleep(seconds: int) -> None:
        nonlocal now
        now += seconds

    monkeypatch.setattr(runner, "time", SimpleNamespace(time=lambda: now, sleep=sleep))
    monkeypatch.setattr(runner, "_build_agent_env", lambda *args: {})
    monkeypatch.setattr(runner, "_install_tools", Mock())
    monkeypatch.setattr(runner, "_sync_agent_sessions", Mock())
    monkeypatch.setattr(runner, "_session_sync_loop", Mock())
    monkeypatch.setattr(runner, "_extract_archive_from_container", lambda *args: b"archive")
    monkeypatch.setattr(runner, "get_admin_secret", lambda *args: "test-secret")

    def get(url: str, **kwargs) -> Mock:
        if url.endswith("/usage"):
            return Mock(json=lambda: {})
        assert url.endswith("/history")
        entries = [
            {"status": "completed" if now >= finish else "running"}
            for finish in finish_times
        ]
        score = 80.0 if any(now >= finish for finish in finish_times) else None
        return Mock(json=lambda: {
            "entries": entries, "best_score": score, "best_score_0_100": score,
            "agent_submissions": len(entries), "auto_submissions": 0,
        })

    post = Mock(return_value=Mock(json=lambda: {"token": "test-token"}))
    monkeypatch.setattr(runner.requests, "get", get)
    monkeypatch.setattr(runner.requests, "post", post)
    backend = Mock(backend_name="stub", uses_hostname_egress=True, public_dns=None)
    backend.exec_run_with_timeout.return_value = SimpleNamespace(
        output="agent finished", elapsed_seconds=1, timed_out=False,
    )
    agent = Mock(timeout=1, resume_cmd=None, api_base_env=None, default_api_base_url=None)
    agent.format_run_cmd.return_value = "true"
    task = SimpleNamespace(
        task_id="drain-test", work_image_key="work", judge_image_key="judge",
        game_mode=False, cwd="/workspace", submit_paths=["."],
        work=WorkSpec(instruction="test"), judge=JudgeSpec(cmd="true", timeout=judge_timeout),
    )
    result = runner.run_agent(
        task, agent, SForgeConfig(log_dir=tmp_path), backend, "test-run",
        disable_auto_eval=True, disable_auto_resume=True,
    )
    history_path = tmp_path / "runs/test-run/drain-test/run_history.json"
    assert history_path.exists(), result.agent_output
    history = json.loads(history_path.read_text())
    print(f"timeout={judge_timeout} finish={finish_times} wait={now} "
          f"score={result.best_score} statuses={[e['status'] for e in history['entries']]}")
    assert result.archive == b"archive"
    assert result.best_score == expected_score
    assert result.best_score_0_100 == expected_score
    assert now == expected_wait
    assert all(e["status"] == "completed" for e in history["entries"]) == (
        not finish_times or max(finish_times) <= expected_wait
    )
    assert post.call_count == 1  # Registration only; final archive is not submitted.
