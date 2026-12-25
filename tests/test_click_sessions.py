import copy
import json
import random

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "click_sessions"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "no user: the user before it on the device": [
        ("for i in reversed(range(len(ordered))):", "for i in range(len(ordered)):")],
    "no user: always left out": [("owners[i] = following.get(device)", "pass")],
    "same time: not in the order listed": [
        ('key=lambda event: event["time"])\n    owners',
         'key=lambda event: (event["time"], event["type"]))\n    owners')],
    "devices: sessions apart": [
        ("        users.setdefault(owner, []).append(event)",
         '        users.setdefault(owner and (owner, event["device"]), []).append(event)'),
        ("+= _sessions(user, events,", "+= _sessions(user[0], events,")],
    "repeats: not removed": [("<= repeat:", "< 0:")],
    "repeats: exactly repeat seconds is none": [("<= repeat:", "< repeat:")],
    "repeats: measured from the last click, removed or not": [
        ("<= repeat:\n                continue", "<= repeat:\n                kept = event\n                continue")],
    "repeats: the page doesn't matter": [('kept["page"] == event["page"] and', "")],
    "repeats: keep the session going": [
        ("<= repeat:\n                continue",
         '<= repeat:\n                yield event | {"type": "ping", "source": None}\n                continue')],
    "idle: exactly idle seconds is still in time": [("time - latest >= idle", "time - latest > idle")],
    "max_length: no limit": [('or time - now["start"] > max_length', "")],
    "max_length: exactly that long is too long": [('time - now["start"] > max_length',
                                                   'time - now["start"] >= max_length')],
    "ping: doesn't keep the session going": [
        ("                latest = time\n                if",
         '                latest = time if event["type"] == "leave" else latest\n                if')],
    "ping: moves the end": [
        ("                latest = time\n                if",
         '                latest = now["end"] = time\n                if')],
    "leave: doesn't end the session": [("                    left = True\n", "")],
    "leave: doesn't move the end": [('                    now["end"] = time\n', "")],
    "source: another one doesn't end the session": [('source != now["source"])', "False)")],
    "source: only that of the first click": [
        ('if now["source"] is None:', 'if now["clicks"] == 1:')],
    "source: a first one begins a session too": [('and now["source"] is not None and source', "and source")],
    "source: a click without one ends the session": [("(source is not None and now", "(now")],
    "average: all sessions": [('if row["clicks"] >= 2]', "]")],
    "average: rounded down": [("(2 * sum(lengths) + len(lengths)) // (2 * len(lengths))",
                              "sum(lengths) // len(lengths)")],
    "average: half to even": [
        ("(2 * sum(lengths) + len(lengths)) // (2 * len(lengths))", "round(sum(lengths) / len(lengths))")],
}

# Rules that affect each other.
PAIRS = {
    "users filled in, and repeats": ("no user: always left out", "repeats: not removed"),
    "pings, and leaves": ("ping: doesn't keep the session going", "leave: doesn't end the session"),
    "repeats, and sources": ("repeats: not removed", "source: another one doesn't end the session"),
}


def without(changes):
    """The first reference with parts of its text replaced."""
    source = (FOLDER / "check.py").read_text(encoding="utf-8")
    for old, new in changes:
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    space = {}
    exec(source, space)
    return space["reference"]


def make(*events, idle=10, max_length=100, repeat=0):
    """Events are (time, kind, field=value, ...) with kind "ping", "leave", or the page clicked on."""
    rows = []
    for time, kind, *rest in events:
        click = kind not in ("ping", "leave")
        fields = dict(rest)
        rows.append({"time": time, "device": "d", "user": "u", "type": "click" if click else kind,
                     "page": kind if click else None, "source": None} | fields)
    return {"events": rows, "idle": idle, "max_length": max_length, "repeat": repeat}


def spans(reference, *events, **fields):
    """The sessions as (start, end, clicks)."""
    return [(row["start"], row["end"], row["clicks"]) for row in reference(make(*events, **fields))["sessions"]]


@REFERENCES
def test_users(reference):
    nobody, other = ("user", None), ("device", "e")
    data = make((1, "a", nobody), (2, "b", nobody, other), (3, "c", ("user", "v"), other), (900, "leave"), (901, "a",
                nobody))
    result = reference(data)
    assert [(row["user"], row["start"]) for row in result["sessions"]] == [("u", 1), ("v", 2)]
    assert result["left_out"] == 1
    assert spans(reference, (1, "a"), (2, "b", other)) == [(1, 2, 2)]


@REFERENCES
def test_repeats(reference):
    assert spans(reference, (0, "a"), (2, "a"), (3, "a"), (6, "a"), repeat=2) == [(0, 6, 3)]
    assert spans(reference, (0, "a"), (1, "b"), (2, "a"), (2, "a"), repeat=2) == [(0, 2, 3)]
    assert spans(reference, (0, "a"), (1, "leave"), (2, "a"), (3, "b"), repeat=2) == [(0, 1, 1), (3, 3, 1)]
    assert spans(reference, (0, "a"), (9, "a"), (10, "b"), repeat=9) == [(0, 0, 1), (10, 10, 1)]


@REFERENCES
def test_the_end_of_a_session(reference):
    assert spans(reference, (0, "a"), (9, "b"), (19, "c")) == [(0, 9, 2), (19, 19, 1)]
    assert spans(reference, (0, "a"), (9, "ping"), (18, "b"), (20, "ping")) == [(0, 18, 2)]
    assert spans(reference, (0, "a"), (9, "b"), (12, "c"), (13, "d"), max_length=12) == [(0, 12, 3), (13, 13, 1)]
    assert spans(reference, (0, "ping"), (1, "a"), (2, "leave"), (3, "leave"), (3, "b")) == [(1, 2, 1), (3, 3, 1)]
    assert spans(reference, (5, "leave"), (5, "a"), (5, "leave"), (5, "b")) == [(5, 5, 1), (5, 5, 1)]


@REFERENCES
def test_sources_and_the_average(reference):
    ad, mail = ("source", "ad"), ("source", "mail")
    result = reference(make((0, "a"), (1, "b", ad), (2, "c"), (3, "d", ad), (4, "e", mail), (6, "f"), idle=9))
    assert [(row["start"], row["source"]) for row in result["sessions"]] == [(0, "ad"), (4, "mail")]
    assert result["average"] == 3
    assert reference(make((0, "a"), (5, "leave")))["average"] is None
    assert reference(make()) == {"sessions": [], "average": None, "left_out": 0}


GOOD_DATA = make((3, "a"), (5, "b"))
GOOD = {"sessions": [{"user": "u", "start": 3, "end": 5, "clicks": 2, "source": None}], "average": 2, "left_out": 0}
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    row = GOOD["sessions"][0]
    bad = [None, [], 3, "abc", {}, NESTED, GOOD["sessions"], GOOD | {"extra": 1}, GOOD | {"sessions": []},
           GOOD | {"sessions": None}, GOOD | {"average": 2.0}, GOOD | {"average": None}, GOOD | {"left_out": False}]
    bad += [GOOD | {"sessions": [row | change]} for change in (
        {"user": "U"}, {"start": 3.0}, {"end": 4}, {"clicks": "2"}, {"source": ""}, {"more": 1}, {"end": 10**5000},
        {"end": NESTED})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    def is_name(text):
        return 1 <= len(text) <= 20 and set(text) <= set("abcdefghijklmnopqrstuvwxyz0123456789-/")

    assert set(data) == {"events", "idle", "max_length", "repeat"} and len(data["events"]) <= 300
    assert all(type(data[key]) is int and low <= data[key] <= 1_000_000
               for key, low in (("idle", 1), ("max_length", 1), ("repeat", 0)))
    for event in data["events"]:
        assert set(event) == {"time", "device", "user", "type", "page", "source"}
        assert type(event["time"]) is int and 0 <= event["time"] <= 2 * 10**9 and is_name(event["device"])
        assert event["type"] in ("click", "ping", "leave") and (event["page"] is not None) == (event["type"] == "click")
        assert all(event[key] is None or is_name(event[key]) for key in ("user", "page", "source"))
        assert event["source"] is None or event["type"] == "click"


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
    return Truth(Task(FOLDER))  # raises if the two references disagree anywhere


def test_truth_inputs_are_valid_and_the_references_leave_them_alone(truth):
    before = copy.deepcopy(truth.inputs)
    for data in truth.inputs:
        assert_valid(data)
        assert json.dumps(first.reference(data)) == json.dumps(second.reference(data))
    assert truth.inputs == before


@pytest.mark.parametrize("rule", RULES)
def test_every_rule_decides_at_least_60_truth_inputs(truth, rule):
    changed = without(RULES[rule])
    decided = sum(first.check(data, changed(data)) is not None for data in truth.inputs)
    print(f"{rule}: {decided} of {len(truth.inputs)}")
    assert decided >= 60


@pytest.mark.parametrize("pair", PAIRS)
def test_every_pair_of_rules_meets_in_at_least_60_truth_inputs(truth, pair):
    """Inputs on which slipping in both rules gives another answer than slipping in either one alone."""
    one, other = PAIRS[pair]
    slips = [without(RULES[one]), without(RULES[other]), without(RULES[one] + RULES[other])]
    met = 0
    for data in truth.inputs:
        alone, also_alone, both = (json.dumps(slip(data)) for slip in slips)
        met += both not in (alone, also_alone)
    print(f"{pair}: {met} of {len(truth.inputs)}")
    assert met >= 60


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}
