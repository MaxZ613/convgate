"""What every task must keep to, whatever it is about."""
import pytest

from convgate.task import TASKS, Task

NAMES = sorted(path.parent.name for path in TASKS.glob("*/spec.md"))


@pytest.mark.parametrize("name", NAMES)
def test_every_example_output_is_right(name):
    task = Task(TASKS / name)
    assert task.examples
    for example in task.examples:
        assert task.checker.check(example["input"], example["output"]) is None


@pytest.mark.parametrize("name", NAMES)
def test_the_spec_states_the_limits(name):
    spec = " ".join((TASKS / name / "spec.md").read_text(encoding="utf-8").split())
    assert "at most 5 seconds. The process has 512 MB of memory and can't write files." in spec


@pytest.mark.parametrize("name", NAMES)
def test_right_solutions_are_split_in_half(name):
    folder = TASKS / name / "correct"
    tuning, kept = (len(list((folder / half).glob("*.py"))) for half in ("tuning", "kept"))
    assert tuning == kept >= 2
