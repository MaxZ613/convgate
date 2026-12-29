"""The inputs added on 2026-12-29 for the gaps of docs/truth-gaps.md: made-up programs with the slip a gap would let through must fail on them.

tests/gap_slips/<task>.py holds SLIPS = {gap: [functions like `solve` with that slip]}. For a gap about time or memory, where running the
slip is no use in a test, REACHES = {gap: a function that says whether an input is big enough to matter}.
"""
import json
import random
from pathlib import Path

import pytest

from convgate.task import TASKS, load_module
from convgate.truth import SEED

HERE = Path(__file__).parent / "gap_slips"
NAMES = ["click_sessions", "cohort_retention", "field_parser", "grade_book", "invoice_run", "irrigation_plan", "library_loans", "loan_schedule",
         "port_rules", "rating_update", "sensor_rollup", "shift_pay", "survey_scale", "uptime_report"]
ENOUGH = 10


@pytest.mark.parametrize("name", NAMES)
def test_every_gap_is_reached(name):
    folder = TASKS / name
    source, slips = load_module(folder / "truth" / "inputs.py"), load_module(HERE / f"{name}.py")
    first, second = load_module(folder / "check.py"), load_module(folder / "truth" / "second_reference.py")
    problem = load_module(folder / "valid.py").problem
    reaches = getattr(slips, "REACHES", {})
    assert {gap for gap, _, _ in source.GAPS} == slips.SLIPS.keys() | reaches.keys()
    for n, (gap, count, make) in enumerate(source.GAPS):
        rng = random.Random(SEED + 2 + n)  # as in convgate.truth
        inputs = [make(rng) for _ in range(count)]
        assert count == (20 if gap in reaches else 150)
        assert len({json.dumps(data) for data in inputs}) > count * 0.9, gap
        for data in inputs:
            assert problem(data) is None, gap
            assert first.check(data, second.reference(data)) is None, gap
            assert second.check(data, first.reference(data)) is None, gap
        if gap in reaches:
            assert all(reaches[gap](data) for data in inputs), gap
        for slip in slips.SLIPS.get(gap, ()):
            caught = sum(fails(slip, data, first) for data in inputs)
            assert caught >= ENOUGH, f"{gap}: {slip.__name__} fails only {caught} of {count}"


def fails(slip, data, checker):
    try:
        return checker.check(data, slip(json.loads(json.dumps(data)))) is not None
    except Exception:  # a crash is a failure too
        return True
