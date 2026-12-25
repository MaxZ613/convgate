import copy
import json
import random

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "field_parser"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "joined lines: a comment is never continued": [
        ('more = line.endswith("\\\\")',
         'more = line.endswith("\\\\") and not (parts or [line])[0].lstrip(" ").startswith("#")')],
    "joined lines: spaces of the next line kept": [('line = line.lstrip(" ")', "pass")],
    "line numbers: of the last joined line": [
        ("            number = i\n        more", "            number = i\n        number = i\n        more")],
    "line numbers: after joining": [
        ('in _joined(data["text"]):', 'in enumerate((line for _, line in _joined(data["text"])), 1):')],
    "comment: any # outside quotes": [('if i == 0 or line[i - 1] == " ":', "if True:")],
    "comment: only at the start of a line": [('if i == 0 or line[i - 1] == " ":', 'if not line[:i].strip(" "):')],
    "comment: # in quotes too": [
        ('    for i in _outside(line, "#"):', '    for i in [i for i, c in enumerate(line) if c == "#"]:')],
    "quotes: commas in them separate": [
        ('for end in [*_outside(value, ","), len(value)]',
         'for end in [*(i for i, c in enumerate(value) if c == ","), len(value)]')],
    "quotes: spaces in them removed": [
        ("items.append(item[1:-1].replace('\"\"', '\"'))", "items.append(item[1:-1].replace('\"\"', '\"').strip(' '))")],
    "quotes: doubled ones stay double": [
        ("items.append(item[1:-1].replace('\"\"', '\"'))", "items.append(item[1:-1])")],
    "quotes: allowed inside a plain item": [("""elif '"' in item:""", "elif False:")],
    "empty items: kept": [("        elif item:\n", "        elif item or value.strip(' '):\n")],
    "empty items: quoted ones left out too": [
        ("            items.append(item[1:-1]", "            if item != '\"\"':\n                items.append(item[1:-1]")],
    "keys: case-sensitive": [('.strip(" ").lower()', '.strip(" ")')],
    "sections: not case-sensitive": [('name = line[1:-1].strip(" ")', 'name = line[1:-1].strip(" ").lower()')],
    "sections: a repeated header starts afresh": [
        ("current = sections.setdefault(name, {})", "current = sections[name] = {}")],
    "sections: empty ones listed": [("in sections.items() if fields\n", "in sections.items() if fields or name\n")],
    "sections: ordered by their first key": [
        ("current = sections.setdefault(name, {})",
         "current = sections.pop(name, {}) if not sections.get(name) else sections[name]\n"
         "                sections[name] = current")],
    "=: the key keeps its place": [
        ("            current.pop(key, None)\n            if items:\n                current[key] = items",
         "            if items:\n                current[key] = items\n            else:\n                current.pop(key, None)")],
    "=: the first one wins": [
        ("            current.pop(key, None)\n            if items:\n                current[key] = items",
         "            if items:\n                current.setdefault(key, items)\n            else:\n"
         "                current.pop(key, None)")],
    "=: no items changes nothing": [
        ("            current.pop(key, None)\n            if items:\n                current[key] = items",
         "            if items:\n                current.pop(key, None)\n                current[key] = items")],
    "=: no items keeps an empty key": [
        ("            if items:\n                current[key] = items", "            current[key] = items")],
    "+=: the key moves to the end": [
        ("current.setdefault(key, []).extend(items)", "current[key] = current.pop(key, []) + items")],
    "+=: an error for a new key": [
        ("if not equals or not _is_name(key):", "if not equals or not _is_name(key) or (adding and key not in current):")],
    "errors: a bad header ends the section": [
        ("            else:\n                errors.append(number)\n",
         "            else:\n                errors.append(number)\n                current = {}\n")],
    "errors: the good items are kept": [
        ('            items = _items(value)\n        except ValueError:\n            equals = ""\n',
         '            items = _items(value)\n        except ValueError:\n            errors.append(number)\n'
         "            items = [i.strip(' ') for i in value.split(',') if i.strip(' ') and '\"' not in i]\n")],
}

# Cases where two rules affect each other: {the case in words: does an input hold it?}
PAIRS = {
    "a comment swallows the next line": lambda data: any(
        "#" in a.split('"')[0] and a.endswith("\\") and b.strip(" ")
        for a, b in zip(data["text"].split("\n"), data["text"].split("\n")[1:])),
    "an error on a line after a joined one": lambda data: any(
        "\\\n" in "\n".join(data["text"].split("\n")[: number]) for number in first.reference(data)["errors"]),
    "a value that is only a comment removes its key": lambda data: any(
        line.replace(" ", "").endswith(("=#", "=#a", "=#c")) and "= #" in line and line[0] != "#"
        for line in data["text"].split("\n") if line),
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


def read(reference, *lines):
    """{section: {key: items}} and the errors."""
    output = reference({"text": "\n".join(lines)})
    return {s["name"]: {f["key"]: f["items"] for f in s["fields"]} for s in output["sections"]}, output["errors"]


def items(reference, value):
    """The items of `k = value`, or None if the line is an error."""
    sections, errors = read(reference, "k = old", "k = " + value)
    return None if errors else sections.get("", {}).get("k", [])


@REFERENCES
def test_items_and_quotes(reference):
    assert items(reference, 'a b ,, "" ,c') == ["a b", "", "c"]
    assert items(reference, '" a, ""b"" # c "') == [' a, "b" # c ']
    assert items(reference, "") == items(reference, " , ,") == []
    assert items(reference, "a = b + c") == ["a = b + c"]
    for value in ('"', '"a', 'a"', 'a "b"', '"a"b"', '"""', '"a" "b"', '"a", "'):
        assert items(reference, value) is None


@REFERENCES
def test_comments(reference):
    assert items(reference, "a#b #c") == ["a#b"]
    assert items(reference, "# a") == []
    assert read(reference, "#k = a", "  # c", "k =#a", 'm = b # "') == ({"": {"k": ["#a"], "m": ["b"]}}, [])


@REFERENCES
def test_joined_lines_and_line_numbers(reference):
    assert read(reference, "k = a,\\", "   b\\", "c", "bad", "# x \\", "m = 1", "bad \\", "bad", "bad\\") == (
        {"": {"k": ["a", "bc"]}}, [4, 7, 9])
    assert read(reference, "k = a \\ ", "m = \\b") == ({"": {"k": ["a \\"], "m": ["\\b"]}}, [])


@REFERENCES
def test_sections(reference):
    text = ["x = 0", "[t]", "[S]", "K = 1", "[s]", "k = 2", "[bad name]", "m = 3", "[ S ] # again", "k += 4", "[t]", "y = 5",
            "[u]", "[]", "[u] v"]
    sections, errors = read(reference, *text)
    assert sections == {"": {"x": ["0"]}, "t": {"y": ["5"]}, "S": {"k": ["1", "4"]}, "s": {"k": ["2"], "m": ["3"]}}
    assert list(sections) == ["", "t", "S", "s"] and errors == [7, 14, 15]


@REFERENCES
def test_setting_keys(reference):
    def fields(*lines):
        sections, errors = read(reference, *lines)
        assert not errors
        return list(sections.get("", {}).items())

    assert fields("a = 1", "b = 2", "A = 3") == [("b", ["2"]), ("a", ["3"])]
    assert fields("a = 1", "b = 2", "a+=3", "a +=") == [("a", ["1", "3"]), ("b", ["2"])]
    assert fields("a = 1", "b += 2", "a =", "a += 3") == [("b", ["2"]), ("a", ["3"])]
    assert fields("a =", "b +=") == []
    assert read(reference, "a + = 1", "+= 1", "= 1", "a b = 1", "a") == ({}, [1, 2, 3, 4, 5])


GOOD_DATA = {"text": "k = a, b\n[s]\nk = c\nbad"}
GOOD = {"sections": [{"name": "", "fields": [{"key": "k", "items": ["a", "b"]}]},
                     {"name": "s", "fields": [{"key": "k", "items": ["c"]}]}], "errors": [4]}
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    one, two = GOOD["sections"]
    bad = [None, [], 3, "abc", {}, NESTED, GOOD["sections"], GOOD | {"errors": []}, GOOD | {"errors": [4.0]},
           GOOD | {"errors": NESTED}, GOOD | {"errors": [10**5000]}, GOOD | {"extra": 1}, GOOD | {"sections": NESTED},
           GOOD | {"sections": [two, one]}, GOOD | {"sections": [one]}, GOOD | {"sections": [one, two, two]}]
    bad += [GOOD | {"sections": [one | change, two]} for change in (
        {"name": None}, {"fields": []}, {"fields": {"k": ["a", "b"]}}, {"more": 1},
        {"fields": [{"key": "k", "items": ["b", "a"]}]}, {"fields": [{"key": "k", "items": "ab"}]},
        {"fields": [{"key": "k", "items": ["a", NESTED]}]})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    assert set(data) == {"text"} and type(data["text"]) is str and len(data["text"]) <= 20_000
    assert all(" " <= c <= "~" or c == "\n" for c in data["text"])
    assert not any(line.endswith("\\\\") for line in data["text"].split("\n"))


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
    met = sum(bool(PAIRS[pair](data)) for data in truth.inputs)
    print(f"{pair}: {met} of {len(truth.inputs)}")
    assert met >= 60


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}
