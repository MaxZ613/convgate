"""convgate.gaps: what the added inputs do to a saved verdict."""
from convgate import gaps
from convgate.runner import NOT_RUN
from convgate.truth import N, Truth

RIGHT = {"verdict": "right", "failures": [], "not_run": 0}


def test_a_new_failure_makes_an_answer_wrong_and_the_old_ones_stay():
    found = {"a": ([[N + 3, "x"]], 0), "b": ([], 2)}
    assert gaps.added(RIGHT, found) == {"verdict": "wrong", "failures": [[N + 3, "x"]], "not_run": 2, "not_run_old": 0}
    old = {"verdict": "wrong", "failures": [[5, "y"]], "not_run": 0}
    assert gaps.added(old, found)["failures"] == [[5, "y"], [N + 3, "x"]]
    assert gaps.added(old, {"a": ([], 0)}) == old


def test_adding_twice_changes_nothing():
    found = {"a": ([[N + 3, "x"]], 4)}
    for saved in (RIGHT, {"verdict": "wrong", "failures": [[1, "y"]], "not_run": 7}):
        once = gaps.added(saved, found)
        assert gaps.added(once, found) == once
        assert once["not_run"] == saved["not_run"] + 4


def test_an_unusable_reply_stays_unusable():
    assert gaps.added({"verdict": "unusable", "why": "", "failures": [], "not_run": 0}, {"a": ([[N, "x"]], 0)})["verdict"] == "unusable"


def test_each_gap_is_run_on_its_own_and_keeps_its_numbers(monkeypatch):
    truth = Truth.__new__(Truth)
    truth.inputs, truth.gaps = [0, 1, 2, 3, 4], {2: "a", 3: "a", 4: "b"}
    truth._judge = lambda index, data, output: None if output == data else "wrong"
    from convgate import runner

    def run(path, inputs, command=None):  # hangs for good on 2
        results = [runner.Result(value=data if data != 4 else 0) for data in inputs]
        return results if 2 not in inputs else [runner.Result(error="timed out after 5 s"), *[runner.Result(error=NOT_RUN)] * (len(inputs) - 1)]

    monkeypatch.setattr(runner, "run", run)
    assert gaps.by_gap(truth, "x") == {"a": ([[2, "timed out after 5 s"]], 1), "b": ([[4, "wrong"]], 0)}


def test_labels_of_all_three_models_are_found():
    places = gaps.labelled("shift_pay").keys()
    assert {place.split("/")[0] for place in places} == {"c", "stronger"}
