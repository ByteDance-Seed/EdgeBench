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

from __future__ import annotations

import importlib
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from sforge.harness.config import SForgeConfig
from sforge.harness.task_spec import JudgeSpec, WorkSpec

runner = importlib.import_module("sforge.harness.run_agent")


@pytest.mark.parametrize("judge_timeout,finish,score,wait", [
    (1200, 1050, 80.0, 1050),    # late grade is kept
    (600, 750, 80.0, 750),       # 900 s floor
    (600, 0, 80.0, 0),           # nothing pending
    (600, 10000, None, 900),     # stuck judge, floor
    (1200, 10000, None, 1260),   # stuck judge
])
def test_drain_waits_for_judge_timeout(monkeypatch, tmp_path, judge_timeout, finish, score, wait):
    now = 0

    def sleep(seconds):
        nonlocal now
        now += seconds

    def get(url, **kwargs):
        done = now >= finish
        best = 80.0 if done else None
        return Mock(json=lambda: {} if url.endswith("/usage") else {
            "entries": [{"status": "completed" if done else "running"}],
            "best_score": best, "best_score_0_100": best,
        })

    monkeypatch.setattr(runner, "time", SimpleNamespace(time=lambda: now, sleep=sleep))
    post = Mock(return_value=Mock(json=lambda: {"token": "test"}))
    monkeypatch.setattr(runner, "requests", Mock(get=get, post=post))
    monkeypatch.setattr(runner, "_extract_archive_from_container", lambda *args: b"archive")
    for name in ("_build_agent_env", "_install_tools", "_sync_agent_sessions", "_session_sync_loop"):
        monkeypatch.setattr(runner, name, Mock(return_value={}))
    backend = Mock(backend_name="stub", uses_hostname_egress=True, public_dns=None)
    backend.exec_run_with_timeout.return_value = SimpleNamespace(
        output="", elapsed_seconds=1, timed_out=False)
    agent = Mock(timeout=1, resume_cmd=None, api_base_env=None, default_api_base_url=None)
    agent.format_run_cmd.return_value = "true"
    task = SimpleNamespace(
        task_id="drain-test", work_image_key="work", judge_image_key="judge", game_mode=False,
        cwd="/workspace", submit_paths=["."], work=WorkSpec(instruction="test"),
        judge=JudgeSpec(cmd="true", timeout=judge_timeout))
    result = runner.run_agent(task, agent, SForgeConfig(log_dir=tmp_path), backend, "test-run",
                              disable_auto_eval=True, disable_auto_resume=True)
    assert (result.best_score, now) == (score, wait), result.agent_output
