"""What must hold for any right answer of field_parser, without parsing the text.

Kinds: 1 a fact about the output, 2 a conserved total, 3 how the output follows a change of the input.
`starts` below only knows which lines of the file are continued: a line of the file is part of the one before it if that
one ends in a backslash.
"""
import re

NAME = re.compile(r"[A-Za-z0-9._-]+")
# One line each, wrong by a single rule of the spec
BAD = ["[]", "[ ]", "[a b]", "[new", "[new] x", "[new]]", "[a+b]", "keep 14", "= 1", "+= 1", "my key = 1", 'new = a"b', 'new = a"b"',
       'new = "a" b', 'new = "a', 'new = "', 'new = "a"b"', 'new = x, "a"b, y', '"new" = 1', "new + = 1", "new++= 1",
       "ne,w = 1", 'new = """', '[new] = 1', 'new = "a" "b"']
# One line each: what is written after `new =`, and the items it stands for
GOOD = [("a, b", ["a", "b"]), ('"a, b", c', ["a, b", "c"]), ('" a "', [" a "]), ('"a ""b"" c"', ['a "b" c']), ('""', [""]),
        (", a,, b ,", ["a", "b"]), ('a, "", b', ["a", "", "b"]), ('"a # b"  # c', ["a # b"]), ("a#b, c", ["a#b", "c"]),
        ("a = b", ["a = b"]), ("a b  c", ["a b  c"]), ("a # b", ["a"]), ('""""', ['"']), ('"a#b", #c', ["a#b"]), ("a\\b", ["a\\b"]),
        ("Big", ["Big"]), ("a+=b", ["a+=b"]), ('"[a]"', ["[a]"])]


def starts(lines):
    """The places in `lines` where a line begins that isn't the continuation of another."""
    return [i for i in range(len(lines)) if i == 0 or not lines[i - 1].endswith("\\")]


def check(data, output):
    lines = data["text"].split("\n")
    # kind 1 (Output): shape
    if type(output) is not dict or set(output) != {"sections", "errors"}:
        return "not an object with the keys sections and errors"
    errors, sections = output["errors"], output["sections"]
    if type(errors) is not list or type(sections) is not list or any(type(n) is not int for n in errors):
        return "errors or sections has the wrong shape"
    # kind 1 (Output, Lines): the numbers rise, and each is that of the first line of a joined one that isn't empty
    if any(a >= b for a, b in zip(errors, errors[1:])):
        return "errors is not in order"
    if not {n - 1 for n in errors} <= set(starts(lines)) or any(not lines[n - 1].strip(" ") for n in errors):
        return "errors has the number of a line that can't have one"
    names = []
    for section in sections:
        if type(section) is not dict or set(section) != {"name", "fields"} or type(section["name"]) is not str:
            return "a section has the wrong shape"
        # kind 1 (Errors, Section headers): what a name is made of
        if section["name"] and not NAME.fullmatch(section["name"]):
            return "a section has a name that isn't allowed"
        names.append(section["name"])
        # kind 1 (Output): sections without keys are left out
        if type(section["fields"]) is not list or not section["fields"]:
            return "a section without fields is listed"
        keys = []
        for field in section["fields"]:
            if type(field) is not dict or set(field) != {"key", "items"} or type(field["key"]) is not str:
                return "a field has the wrong shape"
            # kind 1 (Fields): what a key is made of
            if not NAME.fullmatch(field["key"]) or field["key"] != field["key"].lower():
                return "a key isn't allowed or not in lower case"
            keys.append(field["key"])
            # kind 1 (Setting keys): a key always has items
            if type(field["items"]) is not list or not field["items"] or any(type(i) is not str for i in field["items"]):
                return "a key has no list of items"
        # kind 1 (Setting keys): a key is in its section once
        if len(set(keys)) < len(keys):
            return "a key is listed twice"
    # kind 1 (Section headers, Output): a section is listed once, the one of the empty name first
    if len(set(names)) < len(names) or "" in names[1:]:
        return "the sections are listed twice or in the wrong order"
    return None


# ---- changes ----

def same(data, rng):
    """Many edits at once, none of which has an effect, and none of which moves a line."""
    lines = data["text"].split("\n")
    begin = set(starts(lines))
    for i, line in enumerate(lines):
        whole = i in begin and not line.endswith("\\")
        # Fields: keys are not case-sensitive
        if i in begin and rng.random() < 0.5:
            line = re.sub(r"^ *[A-Za-z0-9._-]+(?= *\+?=)", lambda match: match[0].swapcase(), line)
        # Comments: a comment is removed, so one more changes nothing (all quotes on the line are closed)
        if whole and "#" not in line and line.count('"') % 2 == 0 and rng.random() < 0.4:
            line += rng.choice([" # note", " #", ' # it"s, x = 1', " #[new]"])
        # Comments, Lines: spaces at the start and end of a line are removed
        if rng.random() < 0.3:
            line = " " * rng.randint(1, 3) + line
        if whole and rng.random() < 0.3:
            line += "  "
        lines[i] = line
    return {"text": "\n".join(lines)}


# Blank lines that come in, known by their first line
BLANK = {"# new = 1": ["# new = 1"], "            \\": ["            \\", "  \\", ""], "#new \\": ["#new \\", " new = 1"],
         "             ": ["             "]}


def cut(data, rng):
    """Lines are continued at more places, and blank lines and comments come in: all this only moves lines."""
    lines, new = data["text"].split("\n"), []
    if set(lines) & set(BLANK):
        return None
    begin = set(starts(lines))
    for i, line in enumerate(lines):
        if i in begin and rng.random() < 0.15:
            new += rng.choice(list(BLANK.values()))
        places = [p for p in range(len(line)) if line[p] != " " and (p == 0 or line[p - 1] != "\\")]
        if places and rng.random() < 0.35:
            p = rng.choice(places)
            new += [line[:p] + "\\", " " * rng.choice([0, 1, 3]) + line[p:]]
        else:
            new.append(line)
    return {"text": "\n".join(new)}


def bad(data, rng):
    """Lines with an error come in between the others."""
    lines, new = data["text"].split("\n"), []
    begin = set(starts(lines))
    for i, line in enumerate(lines):
        if i in begin and rng.random() < 0.3:
            new.append(rng.choice(BAD))
        new.append(line)
    return {"text": "\n".join(new)}


def ordinary(data, rng):
    """Every # directly after a character other than a space becomes a %: both are ordinary characters there."""
    return {"text": re.sub(r"(?<=[^ \n#])#", "%", data["text"])}


def closed(text):
    """The text with an end that further lines can follow."""
    return text[:-1] + "\n" if text.endswith("\\") else text + "\n"


FRONT = "new0 = 1\nnew1 = 2\nNEW0 += 3\n"


def appended(data, rng):
    """New keys at the very start and new sections at the end. Names with new in them occur nowhere else."""
    if "new" in data["text"].lower():
        return None
    one, two, three = (rng.choice(GOOD)[0] for _ in range(3))
    block = ["[newb]", "[ newa ]", f"k1 = {one}", "[a new]", f"K2={two}", "[newB]", "k = 1", "[newb]", "x = 1", "y = 1", "z += 1",
             "w = 1", f"X = {three}", "y += 2 , 3", "w =", "z += ,", "v =", "u += ,", "[newa]", "k1 += last"]
    return {"text": FRONT + closed(data["text"]) + "\n".join(block)}


def set_again(data, rng):
    """At the end of the file, a key of each of a few sections is set, added to or removed."""
    text = data["text"]
    names = sorted(set(re.findall(r"^\[ *([A-Za-z0-9._-]+) *\] *$", text, re.M)))
    keys = re.findall(r"^ *([A-Za-z0-9._-]+) *\+?=", text, re.M)
    if not names or not keys:
        return None
    lines = []
    for name in rng.sample(names, min(3, len(names))):
        lines += [f"[{name}]", f"{rng.choice(keys)} {rng.choice(['=', '=', '+=', '+='])} {rng.choice(['last', 'last, last2', ','])}"]
    return {"text": closed(text) + "\n".join(lines)}


def changes(data, rng):
    made = [bad, appended, set_again, rng.choice([cut, cut, same])]
    if rng.random() < 0.3:
        made.append(ordinary)
    rng.shuffle(made)
    made = [(change.__name__, change(data, rng)) for change in made]
    return [(name, new) for name, new in made if new and new != data and len(new["text"]) <= 20_000]


def compare(name, data, output, changed, changed_output):
    return globals()["compare_" + name](data, output, changed, changed_output)


def compare_same(data, output, changed, changed_output):
    # kind 3: no edit made may have an effect; the rules are named in same()
    return None if output == changed_output else "a change without effect changed the answer"


def compare_cut(data, output, changed, changed_output):
    # kind 3 (Lines, Comments): the spaces and backslash of a continued line are removed, and blank lines are skipped
    if output["sections"] != changed_output["sections"]:
        return "continuing lines or adding blank ones changed the sections"
    # kind 3 (Lines): the errors stay with their lines, which have other numbers now
    lines = changed["text"].split("\n")
    places = zip(starts(data["text"].split("\n")), (i for i in starts(lines) if lines[i] not in BLANK))
    moved = {old + 1: new + 1 for old, new in places}
    if [moved.get(n) for n in output["errors"]] != changed_output["errors"]:
        return "the numbers of the lines with an error didn't move with the lines"
    return None


def compare_bad(data, output, changed, changed_output):
    # kind 3 (Errors): a line with an error has no effect at all
    if output["sections"] != changed_output["sections"]:
        return "lines with an error changed the sections"
    # kind 3 (Errors): just the new lines are reported as well, and the others move
    old, moved, wrong = data["text"].split("\n"), {}, []
    for number, line in enumerate(changed["text"].split("\n"), 1):
        if len(moved) < len(old) and line == old[len(moved)]:
            moved[len(moved) + 1] = number
        else:
            wrong.append(number)
    if sorted([moved[n] for n in output["errors"]] + wrong) != changed_output["errors"]:
        return "errors is not the old ones and the new lines"
    return None


def compare_ordinary(data, output, changed, changed_output):
    # kind 3 (Comments): a # directly after another character is as ordinary as a %
    def plain(sections):
        return [(s["name"], [(f["key"], [i.replace("#", "%") for i in f["items"]]) for f in s["fields"]]) for s in sections]

    if output["errors"] != changed_output["errors"] or plain(output["sections"]) != plain(changed_output["sections"]):
        return "a # inside a word is not an ordinary character"
    return None


def compare_appended(data, output, changed, changed_output):
    lines, count = changed["text"].split("\n"), 20
    block = lines[-count:]
    one, two, three = (dict(GOOD)[block[i].split("=", 1)[1].strip(" ")] for i in (2, 4, 12))
    # kind 3 (Errors): one new line is wrong, and the first three lines move the others
    if changed_output["errors"] != [n + 3 for n in output["errors"]] + [len(lines) - count + 4]:
        return "errors is not the old ones and the new line"
    # kind 3 (Section headers): fields before the first header are in the section of the empty name, here as its first ones
    front = [{"key": "new0", "items": ["1", "3"]}, {"key": "new1", "items": ["2"]}]
    old = output["sections"]
    if old and old[0]["name"] == "":
        old = [{"name": "", "fields": front + old[0]["fields"]}] + old[1:]
    else:
        old = [{"name": "", "fields": front}] + old
    if changed_output["sections"][:len(old)] != old:
        return "new sections changed the ones before them"
    # kind 3 (Output, Section headers): the new sections come last, in the order of their first headers; names are
    # case-sensitive; a header with an error doesn't begin a section. (Setting keys): each new key is set, added to or
    # removed by lines of its own. (Fields): each value tries one rule for items, see GOOD
    new = [{"name": "newb", "fields": [{"key": "y", "items": ["1", "2", "3"]}, {"key": "z", "items": ["1"]},
                                       {"key": "x", "items": three}]},
           {"name": "newa", "fields": [{"key": "k1", "items": one + ["last"]}, {"key": "k2", "items": two}]},
           {"name": "newB", "fields": [{"key": "k", "items": ["1"]}]}]
    return None if changed_output["sections"][len(old):] == new else "the new sections are not as they were added"


def compare_set_again(data, output, changed, changed_output):
    # kind 3 (Errors): no line with an error came in
    if output["errors"] != changed_output["errors"]:
        return "lines at the end changed the errors"
    block = changed["text"][len(closed(data["text"])):].split("\n")
    before = {s["name"]: [(f["key"], f["items"]) for f in s["fields"]] for s in output["sections"]}
    after = {s["name"]: [(f["key"], f["items"]) for f in s["fields"]] for s in changed_output["sections"]}
    for header, line in zip(block[::2], block[1::2]):
        name, (key, operator, value) = header[1:-1], line.split(" ", 2)
        key, items = key.lower(), [item for item in value.split(", ") if item != ","]
        fields, had = before.get(name, []), dict(before.get(name, []))
        others = [field for field in fields if field[0] != key]
        if operator == "=" or (items and key not in had):
            # kind 3 (Setting keys): the key gets just these items and the last place, or is removed if there are none
            fields = others + [(key, items)] * bool(items)
        elif items:
            # kind 3 (Setting keys): the items are added to the ones it has, and it keeps its place
            fields = [(k, had[k] + items if k == key else i) for k, i in fields]
        before[name] = fields
    if {name: fields for name, fields in before.items() if fields} != after:
        return "setting keys at the end didn't do just that"
    # kind 3 (Output): the order of the sections stays
    stay = [s["name"] for s in output["sections"] if s["name"] in after]
    if [name for name in after if name in set(stay)] != stay:
        return "setting keys at the end changed the order of the sections"
    return None
