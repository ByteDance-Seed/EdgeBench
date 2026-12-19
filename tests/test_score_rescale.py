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

from sforge.harness.score_rescale import parse_rescale_spec, rescale_score


def test_no_rescale_table_stays_none():
    assert parse_rescale_spec(None) is None
    assert parse_rescale_spec({}) is None
    assert rescale_score(None, 0.5) is None


def test_valid_linear_spec_still_rescales():
    spec = parse_rescale_spec({"kind": "linear", "lower": 0.0, "upper": 1.0})
    assert rescale_score(spec, 0.5) == 50.0


def test_unknown_kind_is_rejected_instead_of_clipping_raw():
    with pytest.raises(ValueError, match="kind"):
        parse_rescale_spec({"kind": "liner", "lower": 0.0, "upper": 1.0})


def test_missing_kind_is_rejected():
    with pytest.raises(ValueError, match="kind"):
        parse_rescale_spec({"lower": 0.0, "upper": 1.0})


def test_missing_required_parameter_is_rejected_at_parse_time():
    with pytest.raises(ValueError, match="upper"):
        parse_rescale_spec({"kind": "linear", "lower": 0.0})
    with pytest.raises(ValueError, match="super_anchor"):
        parse_rescale_spec(
            {"kind": "piecewise_max", "baseline": 0, "rank30": 1, "rank1": 2}
        )


def test_non_numeric_parameter_is_rejected():
    with pytest.raises(ValueError, match="lower"):
        parse_rescale_spec({"kind": "linear", "lower": "0", "upper": 1.0})
    with pytest.raises(ValueError, match="upper"):
        parse_rescale_spec({"kind": "linear", "lower": 0.0, "upper": math.inf})
    with pytest.raises(ValueError, match="upper"):
        parse_rescale_spec({"kind": "linear", "lower": 0.0, "upper": True})


def test_unknown_key_is_rejected():
    with pytest.raises(ValueError, match="uppr"):
        parse_rescale_spec({"kind": "linear", "lower": 0.0, "upper": 1.0, "uppr": 2.0})
