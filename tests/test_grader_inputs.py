"""The inputs graders use, and the truth inputs: allowed by the spec, and no trouble for a right solution."""
import json
import random

import pytest

from convgate import runner, truth
from convgate.graders import random_inputs
from convgate.task import TASKS, Task, load_module

NAMES = sorted(path.parent.name for path in TASKS.glob("*/spec.md"))
SEEDS = (1, 2)
N = 200


def edge_inputs(name, seed):
    generate = load_module(TASKS / name / "edge_inputs.py").generate
    rng = random.Random(seed)
    return [generate(rng) for _ in range(N)]


@pytest.mark.parametrize("name", NAMES)
def test_inputs_are_allowed_by_the_spec(name):
    task, problem = Task(TASKS / name), load_module(TASKS / name / "valid.py").problem
    sources = {
        "example": [example["input"] for example in task.examples],
        "random": [data for seed in SEEDS for data in random_inputs(task, seed, N)],
        "edge": [data for seed in SEEDS for data in edge_inputs(name, seed)],
    }
    for source, inputs in sources.items():
        for index, data in enumerate(inputs):
            assert problem(data) is None, f"{source} input {index}"


@pytest.mark.parametrize("name", NAMES)
def test_truth_inputs_are_allowed_by_the_spec(name):
    problem = load_module(TASKS / name / "valid.py").problem
    generate, rng = load_module(TASKS / name / "truth" / "inputs.py").generate, random.Random(truth.SEED)
    for index in range(truth.N):
        assert problem(generate(rng)) is None, f"truth input {index}"
    if more := getattr(load_module(TASKS / name / "truth" / "inputs.py"), "generate_more", None):
        for index in range(2000):
            assert problem(more(rng)) is None, f"added truth input {index}"


@pytest.mark.parametrize("name", NAMES)
def test_edge_inputs_repeat_and_are_json(name):
    first, again = edge_inputs(name, 1), edge_inputs(name, 1)
    assert first == again != edge_inputs(name, 2)
    assert json.loads(json.dumps(first, allow_nan=False)) == first  # no tuples, no keys that are not text


@pytest.mark.parametrize("name", NAMES)
def test_right_solutions_pass_on_edge_inputs(name):
    task, inputs = Task(TASKS / name), edge_inputs(name, 1)
    paths = [path for solution, path in task.solutions().items() if solution.startswith("correct/")]
    assert paths
    for path in paths:
        for index, (data, result) in enumerate(zip(inputs, runner.run(path, inputs))):
            reason = result.error or task.checker.check(data, result.value)
            assert reason is None, f"{path.stem}, input {index}"
