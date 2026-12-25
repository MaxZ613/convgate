"""The streams of inputs, the two ways to judge, and the first failure of each stream."""
from types import SimpleNamespace

import pytest

from convgate import runner
from convgate.measure import Case, by_properties, by_reference, first_failures, passes, plain_stream, targeted_stream


def generate(rng):
    return rng.randint(0, 9)


def changes(data, rng):
    return [("plus ten", data + 10), ("same", data)]


@pytest.fixture
def solution(tmp_path):
    def write(source):
        path = tmp_path / "solution.py"
        path.write_text(source, encoding="utf-8")
        return path

    return write


def test_changed_inputs_count_and_the_stream_is_cut_at_n():
    stream = targeted_stream(generate, changes, seed=1, n=5)
    assert [(case.parent, case.change) for case in stream] == [(None, None), (0, "plus ten"), (0, "same"), (None, None), (3, "plus ten")]
    assert stream[1].data == stream[0].data + 10
    assert stream == targeted_stream(generate, changes, seed=1, n=5) != targeted_stream(generate, changes, seed=2, n=5)
    assert plain_stream(generate, 1, 200)[:5] == plain_stream(generate, 1, 5)


def test_first_failure_is_found_per_stream(solution):
    path = solution("def solve(data): return -1 if data in (7, 60) else data")
    streams = [[Case(n) for n in range(200)], [Case(n) for n in range(100, 300)], [Case(60 + n) for n in range(200)]]
    found = first_failures(path, streams, by_reference(lambda data, output: None if output == data else "no"))
    assert found == [(7, "no"), None, (0, "no")]
    assert [passes(found, size) for size in (5, 7, 8, 200)] == [2, 2, 1, 1]


def test_properties_see_the_input_that_was_changed(solution):
    properties = SimpleNamespace(
        check=lambda data, output: None if output["n"] >= 0 else "negative",
        compare=lambda change, old, old_output, new, output: None if output["n"] - old_output["n"] == new - old else change,
    )
    stream = [Case(1), Case(11, 0, "plus ten"), Case(-5), Case(3)]
    judge = by_properties(properties)
    good = solution("def solve(data): return {'n': data}")
    assert first_failures(good, [stream], judge, sizes=(1, 4)) == [(2, "negative")]
    capped = solution("def solve(data): return {'n': min(data, 10)}")
    assert first_failures(capped, [stream], judge) == [(1, "plus ten")]
    shapeless = solution("def solve(data): return [data]")
    assert first_failures(shapeless, [stream], judge)[0][1].startswith("the property failed on this output: TypeError")


def test_a_stream_is_not_rejected_for_the_hangs_of_others(solution, monkeypatch):
    monkeypatch.setattr(runner, "INPUT_LIMIT", 0.3)
    monkeypatch.setattr(runner, "MAX_TIMEOUTS", 2)
    path = solution("def solve(data):\n    while data < 0: pass\n    return data")
    streams = [[Case(1), Case(-1)], [Case(-1), Case(2)], [Case(3), Case(4)], [Case(5), Case(-1)]]
    found = first_failures(path, streams, by_reference(lambda data, output: None))
    assert [hit and hit[0] for hit in found] == [1, 0, None, 1]
    assert all(hit[1].startswith("timed out") for hit in found if hit)
