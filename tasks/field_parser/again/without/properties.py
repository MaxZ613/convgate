"""Properties of a right answer. None works out the answer. The kinds are those of BRIEF.md: 1 facts, 2 totals, 3 changes."""
import json
import re

LIMIT = 20_000
NAME = re.compile(r"[A-Za-z0-9._-]+")


def _joined(text):
    """The text with its continued lines put together, to look names and items up in."""
    return re.sub(r"\\\n *", "", text)


# ---------------------------------------------------------------- one output

def check(data, output):
    """Why this output can't be right, or None."""
    return _shape(output) or _errors(data["text"], output["errors"]) or _contents(data["text"], output["sections"]) \
        or _totals(data["text"], output)


def _shape(output):
    # Kind 1. Output: objects have exactly the keys shown, and numbers are integers.
    if type(output) is not dict or set(output) != {"sections", "errors"}:
        return "not an object with the keys sections and errors"
    if type(output["errors"]) is not list or any(type(n) is not int for n in output["errors"]):
        return "errors is not a list of integers"
    if type(output["sections"]) is not list:
        return "sections is not a list"
    for section in output["sections"]:
        if type(section) is not dict or set(section) != {"name", "fields"}:
            return "a section is not an object with the keys name and fields"
        if type(section["name"]) is not str or type(section["fields"]) is not list:
            return "a section has a value of the wrong type"
        for field in section["fields"]:
            if type(field) is not dict or set(field) != {"key", "items"}:
                return "a field is not an object with the keys key and items"
            if type(field["key"]) is not str or type(field["items"]) is not list:
                return "a field has a value of the wrong type"
            if any(type(item) is not str for item in field["items"]):
                return "an item is not a string"
    return None


def _errors(text, errors):
    lines = text.split("\n")
    # Kind 1. Output: the numbers of lines, lowest first, each once.
    if any(a >= b for a, b in zip(errors, errors[1:])):
        return "errors is not in rising order"
    if errors and not 1 <= errors[0] <= errors[-1] <= len(lines):
        return "errors has a number that no line has"
    for number in errors:
        # Kind 1. Lines: a joined line has the number of the first of its lines.
        if number > 1 and lines[number - 2].endswith("\\"):
            return f"error {number} is a line that continues the one before"
        # Kind 1. Errors: a blank line is no error, and neither is a line that is only a comment.
        start = lines[number - 1].lstrip(" ")
        if start == "" or start[0] == "#":
            return f"error {number} is a blank line or a comment"
    return None


def _contents(text, sections):
    joined = _joined(text)
    lowered = joined.lower()
    names = [section["name"] for section in sections]
    # Kind 1. Section headers: a name used again goes on with the earlier section, so no name comes twice.
    if len(set(names)) != len(names):
        return "a section comes twice"
    # Kind 1. Output: the section of the empty name is first.
    if "" in names[1:]:
        return "the section of the empty name is not the first"
    for section in sections:
        name, keys = section["name"], [field["key"] for field in section["fields"]]
        # Kind 1. Errors: the characters of a name. The name stands in the input.
        if name and (not NAME.fullmatch(name) or name not in joined):
            return f"{name!r} can't be the name of a section here"
        # Kind 1. Output: sections without keys are left out.
        if not keys:
            return f"section {name!r} has no fields"
        # Kind 1. Setting keys: a section has a key once.
        if len(set(keys)) != len(keys):
            return f"section {name!r} has a key twice"
        for field in section["fields"]:
            key = field["key"]
            # Kind 1. Fields: keys are in lower case. Errors: the characters of a key. The key stands in the input.
            if not NAME.fullmatch(key) or key != key.lower() or key not in lowered:
                return f"{key!r} can't be a key here"
            # Kind 1. Setting keys: a key without items is not in the section.
            if not field["items"]:
                return f"key {key!r} has no items"
            for item in field["items"]:
                if not _stands_in(joined, item):
                    return f"{item!r} does not stand in the input as an item"
    return None


def _stands_in(joined, item):
    # Kind 1. Fields: an item is kept as it is written, with each double quote in it doubled.
    written = item.replace('"', '""')
    if f'"{written}"' in joined:
        return True
    # Kind 1. Fields, Comments: only a quoted item is empty, or has a comma, a double quote, a space at an end or " #".
    if item == "" or item != item.strip(" ") or "," in item or '"' in item or " #" in item:
        return False
    # Kind 1. Comments: an unquoted "#" that starts an item has no space before it.
    if item[0] == "#":
        return f"={item}" in joined or f",{item}" in joined
    return item in joined


def _totals(text, output):
    lines = text.split("\n")
    fields = [field for section in output["sections"] for field in section["fields"]]
    named = sum(section["name"] != "" for section in output["sections"])
    # Kind 2. A line gives at most one of these: an error, a field, the header of a section.
    if len(output["errors"]) + len(fields) + named > 1 + sum(not line.endswith("\\") for line in lines[:-1]):
        return "more errors, fields and sections than lines"
    # Kind 2. Every item follows its own "=" or comma.
    if sum(len(field["items"]) for field in fields) > text.count("=") + text.count(","):
        return "more items than the input has places for"
    return None


# ---------------------------------------------------------------- changed inputs

def changes(data, rng):
    """(name, changed input). The name also holds, as JSON, what was changed."""
    text = data["text"]
    made = [_add_settings(text, rng), _insert_lines(text, rng), _write_differently(text, rng)]
    return [(f"{name} {json.dumps(what)}", {"text": changed}) for name, what, changed in made if len(changed) <= LIMIT]


def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    kind, _, what = name.partition(" ")
    what = json.loads(what)
    if kind == "add":
        return _compare_added(what, output, changed_output)
    # Kind 3, for "insert" and "rewrite". Errors: a line with an error has no effect at all. The other inserted lines and the
    # other ways of writing have none by the rules given where they are made. Lines: numbers are those of the file.
    if changed_output["sections"] != output["sections"]:
        return f"{kind}: the sections are not the same as before"
    return _compare_errors(kind, output["errors"], changed_output["errors"], what["lines"], what["errors"])


def _compare_errors(kind, before, after, added, new):
    """`added` are the numbers of the lines that came in, `new` those of them that are errors."""
    # Kind 3. Lines: the numbers move by the lines that came in before them. Errors: each bad line is reported.
    added, moved, number = set(added), [], 0
    for old in range(1, before[-1] + 1 if before else 1):
        number += 1
        while number in added:
            number += 1
        moved.append(number)
    want = sorted([moved[old - 1] for old in before] + new)
    return None if after == want else f"{kind}: the errors are not those of before, moved, and {new}"


# ---- lines that have no effect, or are errors. K is replaced by a key and S by the name of a section, Z by an unused key.

NO_EFFECT = [
    # Comments: a comment is removed, and a blank line is skipped.
    "", "   ", "#", "# x", "   # [S]", "#K = new", '# say "', "## K = new", '  # "K" = new, "', "#[S]",
    # Lines: joined before comments and quotes are looked at.
    "# off \\\n   K = new", '# " \\\n  K = new', "\\\n", "  \\\n   \\\n", "\\\n# x", "  \\\n  # K = new", "# off \\\n[S]", "#\\\n\\\nK = new",
    # Setting keys: `+=` without items changes nothing.
    "K +=", "K+= , ,", "K += # new", "K += \\\n   # new", "K +\\\n  =",
    # Setting keys: `=` without items removes the key, which was not there.
    "Z =", "Z = , ,", "Z = # new", "Z=\\\n",
]
BAD = [
    # Fields: an item that starts with a double quote ends with another, and has no single one between them.
    'K = "open', 'K = "', 'K = "a" b', 'K = "a"b"', 'K = """', 'K = new, "a"b', 'K = "a" "b"', 'K = "a""', 'K = "it\\"s"',
    'K = "open # x', 'K = "a \\\n   b', 'K += "a" b, new', 'K += new, "', 'K = , "a"b, ""',
    # Fields: an item that does not start with a double quote has none.
    'K = a "b"', 'K += new, x"y', 'K = x"y"', "K = new\\\n   \"x\"", 'K = a "b, c"',
    # Comments: a "#" that does not come after a space is an ordinary character.
    'K = "a"# x', "[S]#x", "K# = new", "[S]\\\n   # x",
    # Comments: the comment is removed first, and with it the "=" or the "]".
    "K # = new", "[S # ]", "K \\\n # = new",
    # Fields, Errors: a field has a "=", and a key of the allowed characters.
    "K", "K: new", "K \\\n  x", "= new", "+= new", "  = new", '"K" = new', "K x = new", "K* = new", "K, Z = new", "K/x = new",
    "K+x = new", 'K" = "new', "K[] = new", "K\\\n[S]", "K =new=\\\n\"",
    # Fields: only the character directly before the "=" is part of the operator.
    "K + = new", "K ++= new", "K + += new", "K + \\\n  = new",
    # Section headers: a line that starts with "[" is a header, and ends with "]".
    "[S", "[S]x", "[S] = new", "[S] x", "[K = 1", "[", "[S];x", "[S\\\n",
    # Errors: a name has at least one character, and only the allowed ones.
    "[]", "[ ]", "[S x]", "[S]]", "[[S]]", "[K = new]", '["S"]', "[S#]", "[S,x]", "[S/x]", "[S] [S]", "[S\\\n x y]", "[=]",
]


def _insert_lines(text, rng):
    lines = text.split("\n")
    keys, sections, unused = _keys(text), _sections(text), _unused(text, rng, 1)[0]
    entries = [(entry, False) for entry in rng.sample(NO_EFFECT, 14)] + [(entry, True) for entry in rng.sample(BAD, 34)]
    rng.shuffle(entries)
    places = [i for i in range(len(lines) + 1) if i == 0 or not lines[i - 1].endswith("\\")]
    at = {}
    for entry in entries:
        at.setdefault(rng.choice(places), []).append(entry)
    result, added, errors = [], [], []
    for i in range(len(lines) + 1):
        for entry, bad in at.get(i, []):
            names = {"K": _any_case(rng, rng.choice(keys)), "S": rng.choice(sections), "Z": unused}
            new = "".join(names.get(char, char) for char in entry).split("\n")
            if bad:
                errors.append(len(result) + 1)
            added += range(len(result) + 1, len(result) + 1 + len(new))
            result += new
        result += lines[i:i + 1]
    return "insert", {"lines": added, "errors": errors}, "\n".join(result)


# ---- the same file, written differently

def _write_differently(text, rng):
    result, added, before = [], [], ""
    lines = text.split("\n")
    share = min(0.35, 20 / len(lines))
    for line in lines:
        alone = not before.endswith("\\") and not line.endswith("\\")
        before = line
        if alone and rng.random() < 0.7:
            line = _reworded(rng, line)
        pieces = _break(rng, line) if rng.random() < share else [line]
        added += range(len(result) + 2, len(result) + 1 + len(pieces))
        result += pieces
    return "rewrite", {"lines": added, "errors": []}, "\n".join(result)


def _reworded(rng, line):
    """The same line in other words. `line` is not joined with another one."""
    start = line.lstrip(" ")
    if start.startswith("["):
        # Section headers: spaces at the start and end of the name don't count.
        if '"' not in line and "#" not in line and line.endswith("]"):
            line = "[" + " " * rng.randint(0, 2) + start[1:-1] + " " * rng.randint(0, 2) + "]"
    elif "=" in line and not start.startswith("#"):
        key, _, value = line.partition("=")
        # Fields: keys are not case-sensitive, and spaces around them don't count.
        key = _any_case(rng, key)
        plus = "+" if key.endswith("+") else ""
        key = key[:len(key) - len(plus)]
        if not key.rstrip(" ").endswith("+"):
            key = key.rstrip(" ")
        key += " " * rng.randint(0, 2) + plus
        if '"' not in line and "#" not in line:
            value = _same_items(rng, value)
        elif not value.lstrip(" ").startswith("#"):
            value = " " * rng.randint(0, 2) + value.lstrip(" ")
        line = f"{key}={value}"
    # Comments: spaces at the start and end are removed, and so is a comment.
    line = " " * rng.choice([0, 0, 1, 3]) + line
    if line.count('"') % 2 == 0 and rng.random() < 0.4:
        line += rng.choice([" # x", " #", '  # "', " #, y", " # ]", " # = 1", " ## 'x", " #\\ "])
    elif rng.random() < 0.3:
        line += "  "
    return line + " " if line.endswith("\\") else line


def _same_items(rng, value):
    """The same items. `value` has no double quotes and no "#"."""
    items = []
    for item in value.split(","):
        item = item.strip(" ")
        # Fields: the double quotes around an item are not part of it.
        if item and rng.random() < 0.4:
            item = f'"{item}"'
        # Fields: spaces around an item are removed.
        items.append(" " * rng.randint(0, 2) + item + " " * rng.randint(0, 1))
        # Fields: items with nothing in them are left out.
        if rng.random() < 0.15:
            items.append(" " * rng.randint(0, 1))
    return ",".join(items)


def _break(rng, line):
    """Lines: a backslash at the end, and the spaces at the start of the next line, are removed when the two are joined."""
    places = [at for at in range(len(line) + 1) if line[at:at + 1] != " " and (at == 0 or line[at - 1] != "\\")]
    cuts = sorted(rng.sample(places, min(len(places), rng.choice([1, 1, 2, 3]))))
    pieces = [line[a:b] for a, b in zip([0, *cuts], [*cuts, len(line)])]
    return [(" " * rng.choice([0, 1, 4]) if i else "") + piece + ("\\" if i < len(cuts) else "")
            for i, piece in enumerate(pieces)]


# ---- new settings, whose effect the spec states

WORDS = ["new", "a4", "Big", "10", "two  words", "x#y", "k=v", "p += q", "[x]", "it's", "C:\\tmp", "back\\", "\\n", ";s", "a:b", "+", "#fc0"]
TEXTS = ["", " ", " pad ", "a, b", ",", "x # y", "# z", 'say "hi"', '"', '""', '", "', '" # "', "dir\\", 'a","b', "[x]", '"x', "k = v", "a4", '\\"']


def _add_settings(text, rng):
    first, one, two, three, *keys = _unused(text, rng, 24)
    one += rng.choice(["", "-1", ".x", "_Y"])
    # Fields: those before the first header belong to the section of the empty name.
    top_items = _some_items(rng)
    top = _field(rng, first, "=", top_items)

    # Section headers: a name that was used before goes on with the earlier section.
    known, lines = [], []
    names, old_keys = _sections(text), _keys(text)
    for name in rng.sample(names, min(len(names), 3)):
        settings = []
        for key in rng.sample(old_keys, min(len(old_keys), 5)):
            operator = rng.choice(["=", "=", "+="])
            items = _some_items(rng) if operator == "+=" or rng.random() < 0.6 else []
            settings.append([key, operator, items])
        lines += [_header(rng, name), *(_field(rng, *setting) for setting in settings)]
        known.append([name, settings])

    fresh = _new_sections(rng, [one, one.swapcase(), two, three], iter(keys), lines)
    # The empty line ends a last line that ends in a backslash.
    changed = "\n".join([top, text, "", *lines])
    return "add", {"top": [first, top_items, top.count("\n") + 1], "known": known, "new": fresh}, changed


def _new_sections(rng, names, keys, lines):
    """Writes settings for sections that the file doesn't have yet. Returns the sections they add."""
    a, b, c, d = ([] for _ in names)

    def put(name, *settings):
        lines.append(_header(rng, name))
        lines.extend(_field(rng, *setting) for setting in settings)

    def new():
        return next(keys), _some_items(rng), _some_items(rng)

    # Output: sections are in the order in which the names first came up, also if the first header has no fields.
    put(names[0])
    # Section headers: names are case-sensitive.
    k, x, _ = new()
    put(names[1], (k, "=", x))
    b.append([k, x])
    # Setting keys: `=` drops the items the key had, and the key is then the last one.
    k, x, y = new()
    k2, x2, _ = new()
    put(names[0], (k, "=", x), (k2, "=", x2), (k, "=", y))
    a += [[k2, x2], [k, y]]
    # Setting keys: `+=` adds to the end, and the key keeps its place.
    k, x, y = new()
    k2, x2, _ = new()
    put(names[2], (k, "=", x), (k2, "=", x2), (k, "+=", y))
    c += [[k, x + y], [k2, x2]]
    # Setting keys: without items the key is removed. Output: a section without keys is left out.
    k, x, _ = new()
    put(names[3], (k, "=", x), (k, "=", []))
    # Setting keys: `+=` works like `=` if the section doesn't have the key, also when it was removed.
    k, x, y = new()
    k2, x2, _ = new()
    put(names[0], (k, "+=", x), (k2, "+=", x2), (k, "=", []), (k, "+=", y))
    a += [[k2, x2], [k, y]]
    # Section headers: the same key in another section is another key.
    x = _some_items(rng)
    put(names[1], (k, "+=", x))
    b.append([k, x])
    # Output: a section keeps its place when all its keys were removed and it gets a new one.
    k, x, _ = new()
    k2, x2, _ = new()
    put(names[2], (c[0][0], "=", []), (c[1][0], "=", []), (k, "=", x), (k2, "=", x2), (k2, "+=", []))
    c[:] = [[k, x], [k2, x2]]
    return [[name, fields] for name, fields in zip(names, (a, b, c, d)) if fields]


def _compare_added(what, output, changed_output):
    before = {section["name"]: _pairs(section) for section in output["sections"]}
    after = {section["name"]: _pairs(section) for section in changed_output["sections"]}
    order = [section["name"] for section in changed_output["sections"]]
    key, items, count = what["top"]
    # Kind 3. Output: the new sections came up last, in this order. Setting keys: they hold what the new lines set.
    new = [name for name, _ in what["new"]]
    if order[-len(new):] != new:
        return f"add: the last sections are not the new ones, {new}"
    for name, fields in what["new"]:
        if after[name] != fields:
            return f"add: the new section {name!r} is not {fields}"
    # Kind 3. Fields: a field before the first header is in the section of the empty name, here as its first key.
    if order[0] != "" or after[""] != [[key, items], *before.get("", [])]:
        return f"add: the section of the empty name is not the one of before with {key!r} in front"
    # Kind 3. Section headers, Setting keys: a header used again goes on with its section, and each line sets another key.
    known = dict(what["known"])
    for name, settings in known.items():
        reason = _compare_known(name, settings, before.get(name, []), after.get(name, []))
        if reason:
            return reason
    # Kind 3. All other sections stay as they were, and the order stays.
    for name, fields in before.items():
        if name and name not in known and after.get(name) != fields:
            return f"add: section {name!r} changed, but no line was added to it"
    if [name for name in order if name in before and name] != [name for name in before if name and name in after]:
        return "add: the sections of before are in another order"
    if set(order) - {"", *before, *known, *new}:
        return "add: there is a section that no line was added to"
    # Kind 3. Lines: the numbers move by the lines put in front. The new lines are no errors.
    return _compare_errors("add", output["errors"], changed_output["errors"], range(1, count + 1), [])


def _compare_known(name, settings, before, after):
    # Kind 3. Setting keys: `=` puts the key last with the new items or removes it, `+=` adds to the end of its items.
    had, touched = dict(map(tuple, before)), {key for key, _, _ in settings}
    stay = {key for key, operator, _ in settings if operator == "+=" and key in had}
    now = dict(map(tuple, after))
    for key, operator, items in settings:
        if now.get(key, []) != (had[key] if key in stay else []) + items:
            return f"add: in section {name!r}, {key!r} does not have the items that {operator} gives it"
    if any(now.get(key) != items for key, items in before if key not in touched) or set(now) - set(had) - touched:
        return f"add: in section {name!r}, a key changed that no line was added for"
    order = [key for key in had if key not in touched or key in stay]
    order += [key for key, _, items in settings if key not in stay and items]
    if [key for key, _ in after] != order:
        return f"add: the keys of section {name!r} are not in the order {order}"
    return None


def _pairs(section):
    return [[field["key"], field["items"]] for field in section["fields"]]


# ---- writing

def _some_items(rng):
    return [rng.choice(WORDS if rng.random() < 0.5 else TEXTS) for _ in range(rng.choice([1, 1, 2, 3]))]


def _header(rng, name):
    line = rng.choice(["[{}]", "[{}]", "  [{}]", "[ {} ]", "[{}  ] ", '[{}] # "x', "[{}] #]"]).format(name)
    return "\n".join(_break(rng, line)) if rng.random() < 0.15 else line


def _field(rng, key, operator, items):
    value = ""
    for i, item in enumerate(items):
        plain = item in WORDS and rng.random() < 0.8
        # Comments: a "#" that does not come after a space is an ordinary character.
        space = "" if plain and item[0] == "#" else " " * rng.randint(0, 2)
        value += "," * (i > 0) + space + (item if plain else '"' + item.replace('"', '""') + '"')
        value += " " * rng.randint(0, 1) + rng.choice(["", "", "", "", "", ", "])
    if not items:
        value = rng.choice(["", " ", ",", " , ,"])
    line = " " * rng.choice([0, 0, 2]) + _any_case(rng, key) + " " * rng.randint(0, 2) + operator + value
    line += rng.choice(["", "", "", "  ", " # x", ' # "', " #, y = 2"])
    if line.endswith("\\"):
        line += " "
    return "\n".join(_break(rng, line)) if rng.random() < 0.25 else line


def _any_case(rng, key):
    return rng.choice([key, key, key.upper(), key.title(), key.swapcase()])


def _keys(text):
    """Words of the input that look like keys, in lower case."""
    found = re.findall(r"^ *([A-Za-z0-9._-]+) *\+?=", _joined(text), re.M)
    return list(dict.fromkeys(key.lower() for key in found)) or ["key"]


def _sections(text):
    """Words of the input that look like names of sections."""
    return list(dict.fromkeys(re.findall(r"^ *\[ *([A-Za-z0-9._-]+) *\]", _joined(text), re.M))) or ["name"]


def _unused(text, rng, count):
    """Words that the input does not have, whatever their case."""
    lowered, words = _joined(text).lower(), []
    while len(words) < count:
        word = "".join(rng.choice("bcdfghjklmnpqrstvwxz") for _ in range(4))
        if word not in lowered and word not in words:
            words.append(word)
    return words
