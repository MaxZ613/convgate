import copy
import json
import random

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "port_rules"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "to null: up to the last port": [('rule["from"] if rule["to"] is None', 'LAST_PORT if rule["to"] is None')],
    "protocol null: any": [
        ('if rule["protocol"] is not None:\n            protocol = rule["protocol"]',
         'protocol = rule["protocol"] or "any"')],
    "protocol null: passed on by rules that are on only": [
        ('if rule["protocol"] is not None:\n            protocol = rule["protocol"]',
         'before = protocol\n        protocol = rule["protocol"] or protocol'),
        ('            active.append((number, protocol, rule["from"], last, rule))',
         '            active.append((number, protocol, rule["from"], last, rule))\n'
         '        else:\n            protocol = before')],
    "enabled: ignored": [('if rule["enabled"]:', "if True:")],
    "numbers: rules that are off are skipped": [
        ("active.append((number,", "active.append((len(active) + 1,")],
    "the first rule decides": [
        ("            decider, action = number, rule[\"action\"]\n",
         "            if not decider:\n                decider, action = number, rule[\"action\"]\n")],
    "final: ignored": [('if rule["final"]:', "if False:")],
    "reset: ignored": [("            decider, action, limits = 0, None, []\n        else",
                       "            pass\n        else")],
    "reset: keeps the limits": [
        ("            decider, action, limits = 0, None, []\n        else",
         "            decider, action = 0, None\n        else")],
    "reset: closes the port": [
        ("            decider, action, limits = 0, None, []\n        else",
         '            decider, action, limits = number, "close", []\n        else')],
    "limit: of the deciding rule": [
        ('            if rule["limit"] is not None:',
         '            limits = []\n            if rule["limit"] is not None:')],
    "limit: a close rule clears it": [
        ('            if rule["limit"] is not None:',
         '            if action == "close":\n                limits = []\n            if rule["limit"] is not None:')],
    "limit: the highest": [("min(limits, default=None)", "max(limits, default=None)")],
    "ranges: one per deciding rule": [("joined = ranges and", 'joined = ranges and decider in ranges[-1]["rule"] and')],
    "ranges: limits not compared": [('ranges[-1]["limit"] == limit and', "")],
    "gaps: never left out": [("gap <= max_gap", "gap <= 0")],
    "gaps: only below max_gap": [("gap <= max_gap", "(gap < max_gap or gap == 0)")],
    "gaps: closed by a rule too": [('gap = None if gap is None or action == "close" else gap + size', "gap += size")],
    "rule of a range: the last one that is read": [
        ('key=lambda number: (row["rule"][number], number)', "key=lambda number: number")],
    "rule of a range: of its first port": [
        ('max(row["rule"], key=lambda number: (row["rule"][number], number))', 'next(iter(row["rule"]))')],
    "rule of a range: lowest number if equal": [('(row["rule"][number], number)', '(row["rule"][number], -number)')],
    "open: ports in listed gaps count": [
        ('return {"open": total,', 'return {"open": sum(row["to"] - row["from"] + 1 for row in ranges),')],
}

# Rules that affect each other.
PAIRS = {
    "limits, and which ranges join": ("limit: of the deciding rule", "ranges: one per deciding rule"),
    "gaps left out, and the rule of a range": ("gaps: never left out", "rule of a range: of its first port"),
    "final, and the lowest limit": ("final: ignored", "limit: of the deciding rule"),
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


def rule(protocol, low, high=None, action="open", limit=None, final=False, enabled=True):
    return {"enabled": enabled, "protocol": protocol, "from": low, "to": high, "action": action, "limit": limit,
            "final": final}


def make(*rules, default="close", max_gap=0):
    return {"rules": list(rules), "default": default, "max_gap": max_gap}


def ranges(reference, *rules, protocol="tcp", **fields):
    return [tuple(row.values()) for row in reference(make(*rules, **fields))[protocol]["ranges"]]


@REFERENCES
def test_protocols_and_numbers(reference):
    rules = [rule(None, 1), rule("tcp", 3, enabled=False), rule(None, 5), rule("udp", 7), rule(None, 9)]
    assert ranges(reference, *rules) == [(1, 1, None, 1), (5, 5, None, 3)]
    assert ranges(reference, *rules, protocol="udp") == [(1, 1, None, 1), (7, 7, None, 4), (9, 9, None, 5)]


@REFERENCES
def test_which_rule_decides(reference):
    shut = rule("any", 3, 4, "close")
    assert ranges(reference, rule("any", 1, 5), shut) == [(1, 2, None, 1), (5, 5, None, 1)]
    assert ranges(reference, shut, rule("any", 1, 5)) == [(1, 5, None, 2)]
    assert ranges(reference, rule("any", 1, 5, final=True), shut) == [(1, 5, None, 1)]
    assert ranges(reference, rule("any", 1, 5, limit=2), rule("any", 1, 4, "reset"), rule("any", 1, 3)) == [
        (1, 3, None, 3), (5, 5, 2, 1)]
    assert ranges(reference, shut, rule("any", 3, 3, "reset", final=True), rule("any", 3, 4, "close"),
        default="open") == [
        (1, 3, None, 0), (5, 65535, None, 0)]


@REFERENCES
def test_limits(reference):
    rules = [rule("any", 1, 4, limit=5), rule("any", 2, 3, "close"), rule("any", 2, 2), rule("any", 4, 4, limit=9)]
    assert ranges(reference, *rules) == [(1, 2, 5, 3), (4, 4, 5, 4)]


@REFERENCES
def test_ranges_and_gaps(reference):
    three = [rule("any", 1, 2), rule("any", 5, 7), rule("any", 10, 12)]
    assert ranges(reference, *three, max_gap=1) == [(1, 2, None, 1), (5, 7, None, 2), (10, 12, None, 3)]
    assert ranges(reference, *three, max_gap=2) == [(1, 12, None, 3)]
    assert reference(make(*three, max_gap=2))["tcp"]["open"] == 8
    assert ranges(reference, *three, rule("any", 4, 4, "close"), max_gap=2) == [(1, 2, None, 1), (5, 12, None, 3)]
    assert ranges(reference, *three, rule("any", 4, 4, "reset"), max_gap=2) == [(1, 12, None, 3)]
    assert ranges(reference, rule("any", 1, 2, limit=1), rule("any", 3, 4), max_gap=9) == [(1, 2, 1, 1), (3, 4, None,
        2)]
    assert ranges(reference) == []


GOOD_DATA = make(rule("tcp", 80), rule("tcp", 90, 95, limit=3))
GOOD = {"tcp": {"open": 7, "ranges": [{"from": 80, "to": 80, "limit": None, "rule": 1},
                                      {"from": 90, "to": 95, "limit": 3, "rule": 2}]},
        "udp": {"open": 0, "ranges": []}}
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    tcp = GOOD["tcp"]
    row = tcp["ranges"][0]
    bad = [None, [], 3, "abc", {}, NESTED, tcp, GOOD | {"extra": 1}, GOOD | {"udp": None}, GOOD | {"udp": tcp},
           GOOD | {"udp": {"open": False, "ranges": []}}]
    bad += [GOOD | {"tcp": tcp | change} for change in (
        {"open": 7.0}, {"open": 8}, {"ranges": tcp["ranges"][:1]}, {"ranges": tcp["ranges"][::-1]}, {"more": 1})]
    bad += [GOOD | {"tcp": tcp | {"ranges": [row | change, tcp["ranges"][1]]}} for change in (
        {"limit": 0}, {"rule": True}, {"rule": 1.0}, {"to": None}, {"more": 1}, {"to": 10**5000}, {"to": NESTED})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    assert set(data) == {"rules", "default", "max_gap"} and data["default"] in ("open", "close")
    assert type(data["max_gap"]) is int and 0 <= data["max_gap"] <= 65535 and len(data["rules"]) <= 100
    for row in data["rules"]:
        assert set(row) == {"enabled", "protocol", "from", "to", "action", "limit", "final"}
        assert type(row["enabled"]) is bool and type(row["final"]) is bool
        assert row["protocol"] in ("tcp", "udp", "any", None) and row["action"] in ("open", "close", "reset")
        assert type(row["from"]) is int and 1 <= row["from"] <= 65535
        assert row["to"] is None or (type(row["to"]) is int and row["from"] <= row["to"] <= 65535)
        assert row["limit"] is None or (
            row["action"] == "open" and type(row["limit"]) is int and 1 <= row["limit"] <= 1_000_000)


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
