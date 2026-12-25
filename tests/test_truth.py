"""A time limit that a busy PC caused is no failure of the solution."""

import pytest

from convgate import runner
from convgate.runner import Result
from convgate.truth import Truth


@pytest.fixture
def truth(monkeypatch):
    """Right answers repeat the input. `slow` holds inputs that time out: "always", or only next to others."""
    found = Truth.__new__(Truth)
    found.inputs = list(range(12))
    found._judge = lambda index, data, output: None if output == data else "wrong"
    found.slow = {}

    def run(path, inputs, command=None):
        results, timeouts = [], 0
        for data in inputs:
            if timeouts == 2:
                results.append(Result(error=runner.NOT_RUN))
            elif found.slow.get(data) == "always" or data in found.slow and len(inputs) > 1:
                timeouts += 1
                results.append(Result(error="timed out after 5 s"))
            else:
                results.append(Result(value=data))
        return results

    monkeypatch.setattr(runner, "run", run)
    return found


def test_a_timeout_that_does_not_come_back_is_no_failure_and_the_rest_is_run(truth):
    truth.slow = dict.fromkeys((1, 3, 5, 6, 9), "busy")
    assert truth.failures("x") == ([], 0)


def test_a_timeout_that_comes_back_counts(truth):
    truth.slow = {4: "always", 5: "always"}
    found, not_run = truth.failures("x")
    assert [failure.index for failure in found] == [4, 5] and not_run == 6
