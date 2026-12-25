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

import re
from pathlib import Path

import pytest

TASKS_DIR = Path(__file__).resolve().parent.parent / "edgebench" / "tasks"

# Task prompts and workspace docs must stay harness-agnostic (see tasks/SCHEMA.md rule 6).
BANNED_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("legacy sebench-submit command", re.compile(r"\bsebench-submit\b", re.IGNORECASE)),
    ("harness-injected sforge-submit command", re.compile(r"\bsforge-submit\b", re.IGNORECASE)),
    ("Harbor/SE-Bench timer daemon path", re.compile(r"/(?:app|home/workspace)/\.timer/")),
    ("Harbor timer daemon wording", re.compile(r"enforced by Harbor", re.IGNORECASE)),
    (
        "hardcoded remote submission limit",
        re.compile(
            r"(?:~?\b100\s+(?:times|submissions|attempts)|limited\s+(?:submissions|attempts)|submission\s+limit)",
            re.IGNORECASE,
        ),
    ),
    ("multi-round score accumulation wording", re.compile(r"accumulate scores each round", re.IGNORECASE)),
    (
        "iterative submission cadence wording",
        re.compile(
            r"(?:\b(?:periodically|frequently)\s+submit\b"
            r"|\bsubmit\b[^\n]{0,80}\b(?:scoring feedback|remote judging|meaningful correctness improvement|when promising)\b"
            r"|\bmove to submit after\b"
            r"|\bsubmit to remote judging\b)",
            re.IGNORECASE,
        ),
    ),
]


def _iter_task_agent_files(task_dir: Path) -> list[Path]:
    files: list[Path] = []
    instruction = task_dir / "instruction.md"
    if instruction.is_file():
        files.append(instruction)
    env_dir = task_dir / "environment"
    if env_dir.is_dir():
        for path in sorted(env_dir.rglob("*")):
            if not path.is_file() or path.name == "Dockerfile":
                continue
            if path.stat().st_size > 2_000_000:
                continue
            files.append(path)
    return files


def _find_violations(text: str) -> list[str]:
    hits: list[str] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for label, pattern in BANNED_PATTERNS:
            if pattern.search(line):
                hits.append(f"L{lineno}: [{label}] {line.strip()}")
    return hits


@pytest.mark.parametrize(
    "sample",
    [
        "Run sebench-submit to evaluate.",
        "Run sforge-submit to evaluate.",
        "cat /app/.timer/remaining_secs",
        "Your wall-clock budget is enforced by Harbor and exposed through a timer daemon:",
        "Remote evaluation has a submission limit (~100 times).",
        "You may submit multiple times to accumulate scores each round.",
        "Periodically submit your current progress to obtain scoring feedback.",
        "Submit after a meaningful correctness improvement.",
        "Do not loop local tests endlessly; move to submit after a few sample checks.",
        "Make extensive use of local tools for testing; submit to remote judging only after finding a robust strategy",
        "Iterate: change algorithm -> ./eval_sample_data.sh -> submit when promising.",
    ],
)
def test_banned_patterns_catch_historical_regressions(sample: str):
    assert _find_violations(sample), f"Expected banned pattern to match historical sample: {sample!r}"


def test_tasks_have_no_stale_harness_instructions():
    violations: list[str] = []
    task_dirs = sorted(p for p in TASKS_DIR.iterdir() if p.is_dir())
    assert task_dirs, f"no task directories found under {TASKS_DIR}"

    for task_dir in task_dirs:
        for file_path in _iter_task_agent_files(task_dir):
            try:
                text = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            rel = file_path.relative_to(TASKS_DIR)
            for hit in _find_violations(text):
                violations.append(f"{rel}:{hit}")

    assert not violations, "Found harness-specific instructions in task definitions:\n" + "\n".join(violations)
