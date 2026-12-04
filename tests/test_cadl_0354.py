"""What the Designer takes from cadl 0.3.54: `cadl amend-diff` writes an
effective time as `period N` for a period and as the time itself for `at:`
(before 0.3.54 a date read "takes effect at at 2026-07-01")."""

from __future__ import annotations

import pytest

cadl = pytest.importorskip("cadl")
if tuple(int(x) for x in cadl.__version__.split(".")[:3]) < (0, 3, 54):
    pytest.skip("the wording of effective times needs cadl 0.3.54", allow_module_level=True)

from backend.services import design_service as ds  # noqa: E402


def test_a_date_is_written_once():
    v1 = ds.load_example("purpose av responder v1")
    v2 = ds.load_example("purpose av responder v2")
    back = ds.amend_diff(v2, v1)
    assert not back["ok"]
    assert ("the new version takes effect at 2026-07-01, not after the old one (2028-07-01)"
            in back["errors"])
    assert not any("at at" in e for e in back["errors"])


def test_a_period_keeps_its_word():
    v1 = ds.load_example("amendment robot town v1")
    v2 = ds.load_example("amendment robot town v2")
    back = ds.amend_diff(v2, v1)
    assert any("takes effect at period 1, not after the old one (period 2)" in e
               for e in back["errors"])
