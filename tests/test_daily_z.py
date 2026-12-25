import copy
import json
import random
import re
from collections import Counter
from datetime import date, datetime
from math import sqrt

import pytest

from convgate.__main__ import main
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "daily_z"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")
boundaries = load_module(FOLDER / "truth" / "boundaries.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])


def make(totals, first_day, last_day, lookback):
    events = [{"at": at if "T" in at else f"{at}T12:00:00Z", "value": value} for at, value in totals]
    return {"events": events, "first_day": first_day, "last_day": last_day, "lookback": lookback}


# Baselines: day 3 has {1, 3}, so mean 2 and deviation sqrt(2). Day 4 has no events. Day 5 has {3, 102}.
DATA = make([("2024-05-01", 1), ("2024-05-02", 3), ("2024-05-03", 100), ("2024-05-03", 2), ("2024-05-05", 3)],
            "2024-05-03", "2024-05-05", 3)
Z3 = 100 / sqrt(2)
Z5 = -49.5 / sqrt(4900.5)
GOOD = [Z3, None, Z5]
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_the_tolerance_is_relative_above_1_and_absolute_below(check):
    assert check(DATA, GOOD) is None
    for sign in (1, -1):
        assert check(DATA, [Z3 * (1 + sign * 0.99e-6), None, Z5]) is None
        assert check(DATA, [Z3 * (1 + sign * 1.01e-6), None, Z5])
        assert check(DATA, [Z3, None, Z5 + sign * 0.99e-6]) is None
        assert check(DATA, [Z3, None, Z5 + sign * 1.01e-6])


@CHECKS
def test_integers_and_floats_are_the_same_number(check):
    data = make([("2024-05-01", 1), ("2024-05-02", 3), ("2024-05-03", 2)], "2024-05-03", "2024-05-03", 2)
    for zero in (0, 0.0, -0.0, 1e-7):
        assert check(data, [zero]) is None
    assert check(data, [False])
    assert check(data, [None])


@CHECKS
@pytest.mark.parametrize("bad", [
    None, {}, "abc", 3, [], GOOD[:2], GOOD + [None],
    [None, None, Z5], [Z3, 0, Z5], [Z3, False, Z5], [Z3, "null", Z5], [Z3, [], Z5],
    [str(Z3), None, Z5], [[Z3], None, Z5], [Z3, None, True], [-Z3, None, Z5],
    [float("nan"), None, Z5], [float("inf"), None, Z5], [float("-inf"), None, Z5], [10**400, None, Z5],
    [10**5000, None, Z5], [Z3, 10**5000, Z5], [NESTED, None, Z5], [Z3, NESTED, Z5],
], ids=lambda bad: type(bad).__name__)
def test_illegal_answers_are_rejected(check, bad):
    assert check(DATA, bad)


@REFERENCES
def test_offsets_decide_the_day(reference):
    def day_of(at):
        # Two baseline days, and the event in question lands on one of three scored days.
        data = make([("2024-02-26", 0), ("2024-02-27", 2), (at, 5)], "2024-02-28", "2024-03-01", 5)
        return [entry is not None for entry in reference(data)].index(True)

    assert day_of("2024-02-29T00:00:00Z") == day_of("2024-02-29T23:59:59Z") == 1
    assert day_of("2024-02-29T00:59:59+01:00") == 0 and day_of("2024-02-29T01:00:00+01:00") == 1
    assert day_of("2024-02-29T22:59:59-01:00") == 1 and day_of("2024-02-29T23:00:00-01:00") == 2
    assert day_of("2024-02-29T23:29:59-00:30") == 1 and day_of("2024-02-29T23:30:00-00:30") == 2
    assert day_of("2024-03-01T05:29:59+05:30") == 1 and day_of("2024-03-01T05:30:00+05:30") == 2


@REFERENCES
def test_the_baseline_is_exactly_the_days_before(reference):
    def score(totals, lookback=3):
        return reference(make([("2024-05-10", 7), *totals], "2024-05-10", "2024-05-10", lookback))[0]

    assert score([]) is None
    assert score([("2024-05-09", 1)]) is None
    assert score([("2024-05-09", 1), ("2024-05-07", 3)]) == pytest.approx(5 / sqrt(2))
    assert score([("2024-05-09", 1), ("2024-05-06", 3)]) is None  # one day too early, and it isn't used to fill a gap
    assert score([("2024-05-09", 1), ("2024-05-07", 1)]) is None  # equal totals
    assert score([("2024-05-09", 4), ("2024-05-09", -4), ("2024-05-08", 2)]) == pytest.approx(6 / sqrt(2))
    zero = make([("2024-05-08", 1), ("2024-05-09", 3), ("2024-05-10", 5), ("2024-05-10", -5)],
                "2024-05-10", "2024-05-10", 3)
    assert reference(zero) == [pytest.approx(-2 / sqrt(2))]


def test_the_examples_are_right():
    for example in Task(FOLDER).examples:
        assert first.check(example["input"], example["output"]) is None
        assert second.check(example["input"], example["output"]) is None


def assert_valid(data):
    """Everything spec.md promises about an input."""
    assert set(data) == {"events", "first_day", "last_day", "lookback"}
    start, end = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    assert 0 <= (end - start).days < 100
    assert 2000 <= start.year and end.year <= 2099
    assert type(data["lookback"]) is int and 2 <= data["lookback"] <= 60
    assert len(data["events"]) <= 100
    for event in data["events"]:
        assert set(event) == {"at", "value"}
        assert type(event["value"]) is int and -100 <= event["value"] <= 100
        assert re.fullmatch(r"20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d(Z|[+-]\d\d:[0-5]\d)", event["at"], re.ASCII)
        assert -12 * 3600 <= datetime.fromisoformat(event["at"]).utcoffset().total_seconds() <= 14 * 3600


@pytest.mark.parametrize("file", ["random_inputs.py", "truth/inputs.py"])
def test_generators_are_seeded_and_valid(file):
    generate = load_module(FOLDER / file).generate

    def some(seed):
        rng = random.Random(seed)
        return [generate(rng) for _ in range(300)]

    assert some(1) == some(1) != some(2)
    for data in some(1):
        assert_valid(data)


@pytest.fixture(scope="module")
def truth():
    return Truth(Task(FOLDER))


def test_truth_inputs_are_valid_and_hit_every_boundary_often(truth):
    before = copy.deepcopy(truth.inputs)
    hits = Counter(case for data in truth.inputs for case in boundaries.cases(data))
    assert set(hits) == {
        "offset moves an event to another day", "offset of -00:MM moves an event to another day",
        "offset moves an event out of the range", "event at 00:00:00 UTC", "event at 23:59:59 UTC",
        "event after the last day", "no events", "day without events in the range", "day whose events sum to 0",
        "exactly 0 baseline totals", "exactly 1 baseline totals", "exactly 2 baseline totals",
        "total exactly lookback days before", "total exactly lookback + 1 days before", "gap inside a baseline",
        "equal baseline totals", "total of 0 in an unequal baseline", "baseline reaches before the first day",
    }
    assert hits.pop("no events") >= 50
    assert min(hits.values()) >= 200
    for data in truth.inputs:
        assert_valid(data)
        first.reference(data), second.reference(data)
    assert truth.inputs == before


# Ways to get the sample variance with floats, from careful to careless.
def _two_passes(xs):
    mean = sum(map(float, xs)) / len(xs)
    return sum((x - mean) ** 2 for x in xs) / (len(xs) - 1)


def _welford(xs):
    mean = spread = 0.0
    for n, x in enumerate(xs, 1):
        step = x - mean
        mean += step / n
        spread += step * (x - mean)
    return spread / (len(xs) - 1)


def _squares_minus_square_of_sum(xs):
    return (sum(float(x) ** 2 for x in xs) - sum(map(float, xs)) ** 2 / len(xs)) / (len(xs) - 1)


def _mean_of_squares_minus_square_of_mean(xs):
    n = len(xs)
    return (sum(float(x) ** 2 for x in xs) / n - (sum(xs) / n) ** 2) * n / (n - 1)


VARIANCES = [_two_passes, _welford, _squares_minus_square_of_sum, _mean_of_squares_minus_square_of_mean]


@pytest.mark.parametrize("variance", VARIANCES, ids=lambda variance: variance.__name__.strip("_"))
def test_four_common_float_formulas_are_safe_within_the_size_limits(variance):
    """100 events of at most 100 bound the sum of all |totals| by 10,000."""
    for n in range(2, 61):
        for total in range(-10_000 // n, 10_000 // n + 1):
            assert variance([total] * n) == 0
    worst = 0
    for n in range(2, 61):
        high = 10_000 // n
        for total in range(high - 200 // n, high + 1):
            xs = [total] * (n - 1) + [total - 1]  # one total off by 1: the smallest deviation there is
            exact = 1 / n  # its sample variance
            worst = max(worst, abs(sqrt(variance(xs) / exact) - 1))
    print(f"worst relative error of the deviation: {worst:.1e}")
    assert worst < 1e-7


@pytest.mark.parametrize("mean", ["sum(x / n for x in xs)", "sum(xs) * (1 / n)"])
def test_truth_notices_a_mean_that_misses_a_deviation_of_0(truth, tmp_path, mean):
    source = (FOLDER / "correct/tuning/datetimes_and_statistics.py").read_text(encoding="utf-8")
    old = "deviation = statistics.stdev(baseline)"
    assert old in source
    lines = f"n, xs = len(baseline), baseline\n        m = {mean}\n        "
    path = tmp_path / "careless.py"
    path.write_text(source.replace(old, lines + "deviation = (sum((x - m) ** 2 for x in xs) / (n - 1)) ** 0.5"))
    failures, not_run = truth.failures(path)
    assert failures and not not_run


@CHECKS
def test_the_edge_of_the_tolerance_is_exact(check):
    data = make([("2024-05-01", -1), ("2024-05-02", 0), ("2024-05-03", 1), ("2024-05-04", 1)],
                "2024-05-04", "2024-05-04", 3)  # exactly 1
    assert check(data, [1]) is None
    assert check(data, [0.999999])  # as a float, a hair more than 1e-6 away


def test_the_table(tmp_path, capsys):
    main(FOLDER, tmp_path, ["correct", "wrong/smoke"])
    rows = [re.split(r"  +", line) for line in capsys.readouterr().out.split("\n\n")[0].splitlines()[1:]]
    correct = {row[0]: row[1:] for row in rows if row[0].startswith("correct/")}
    wrong = {row[0]: row[1:] for row in rows if row[0].startswith("wrong/smoke/")}
    assert len(correct) == 4 and all(cells == ["right", "passes", "passes"] for cells in correct.values())
    assert len(wrong) == 6 and all(re.fullmatch(r"wrong on \d+ of 3000", cells[0]) for cells in wrong.values())
    assert {name.split("/")[-1]: cells[1:] for name, cells in wrong.items()} == {
        "equal_totals_give_zero": ["passes", "passes"],
        "gaps_as_zeros": ["rejects", "rejects"],
        "last_days_with_events": ["rejects", "rejects"],
        "local_days": ["rejects", "rejects"],
        "population_deviation": ["rejects", "rejects"],
        "zero_total_is_no_events": ["passes", "rejects"],
    }
    kept = json.loads((tmp_path / "daily_z_truth_failures.json").read_text(encoding="utf-8"))
    assert set(wrong) <= set(kept)
