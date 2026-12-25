"""The inputs of the targeted and hardened graders: allowed by the spec, repeatable, and `changes` leaves its input alone."""
import copy
import random

import pytest

from convgate.measure import targeted_stream
from convgate.task import TASKS, load_module

NAMES = sorted(path.parent.name for path in TASKS.glob("*/spec.md"))


@pytest.mark.parametrize("name", NAMES)
def test_targeted_inputs(name):
    folder = TASKS / name
    generate, properties = load_module(folder / "targeted_inputs.py").generate, load_module(folder / "properties.py")
    problem = load_module(folder / "valid.py").problem
    for seed in (*range(1, 11), *range(1001, 1011)):
        stream = targeted_stream(generate, properties.changes, seed)
        assert [reason for case in stream if (reason := problem(case.data))] == []
    assert stream == targeted_stream(generate, properties.changes, seed)
    data = generate(random.Random(1))
    before = copy.deepcopy(data)
    properties.changes(data, random.Random(2))
    assert data == before
