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

import math

import pytest

from sforge.harness.grading import select_best
from sforge.harness.task_spec import Benchmark, load_task


def test_select_best_skips_non_finite_and_bool_scores():
    entries = [
        {"score": math.nan, "valid": True, "round": "nan"},
        {"score": True, "valid": True, "round": "bool"},
        {"score": 5, "valid": True, "round": "real"},
    ]
    assert select_best(entries)["round"] == "real"
    assert select_best(entries, direction="minimize")["round"] == "real"


def test_select_best_still_picks_extreme_and_first_on_ties():
    entries = [
        {"score": 5, "valid": True, "round": "first"},
        {"score": 5, "valid": True, "round": "second"},
        {"score": 9, "valid": False, "round": "invalid"},
    ]
    assert select_best(entries)["round"] == "first"
    assert select_best(entries, direction="minimize")["round"] == "first"


def _write_task(tmp_path, direction: str):
    task_dir = tmp_path / "tasks" / "demo"
    task_dir.mkdir(parents=True)
    (task_dir / "instruction.md").write_text("do it")
    (task_dir / "task.toml").write_text(
        'id = "demo"\n'
        "[environment]\n"
        'cwd = "/work"\n'
        "[judge]\n"
        'cmd = "grade"\n'
        "[score]\n"
        f'direction = "{direction}"\n'
    )
    return task_dir, Benchmark(root=tmp_path, name="bench")


def test_load_task_rejects_unknown_direction(tmp_path):
    task_dir, benchmark = _write_task(tmp_path, "minimise")
    with pytest.raises(ValueError, match="direction"):
        load_task(task_dir, benchmark)


def test_load_task_accepts_minimize(tmp_path):
    task_dir, benchmark = _write_task(tmp_path, "minimize")
    assert load_task(task_dir, benchmark).judge.direction == "minimize"
