"""Properties of a right answer that need no reference answer.

Kinds: 1 = a fact about the output, 2 = a total, 3 = how the output changes when the input is changed in a known way.
The name of a change is its label, a space, and what `compare` has to know about it as JSON.
"""
import json
import re

NAME = r"[A-Za-z0-9._-]+"
HEADER = re.compile(rf" *\[ *({NAME}) *\] *")
FIELD = re.compile(rf" *({NAME})( *)(\+?=)( *)")
SIMPLE = re.compile(rf" *({NAME}) *(\+?=)([^\",#\\]*(?:,[^\",#\\]*)*)")
LIMIT = 20_000

NOTES = ["# note", "#", "#x = 1", "# [other]", "# a, b = c", "## old \\\n  = more, [x]", "# off \\\n[gone]"]
QUOTE_NOTES = ['# "', '# say "no', '# "a" "b']
ITEMS = ["a4", "Dark  Blue", "", " ", " lead", "trail ", "a, b", '"', 'say "hi"', '""', "#ffcc00", "c#4", "x # y", "#", "k=v",
         "=", "[tray]", "a\\", "C:\\tmp", "it's", "+", "a4", "10", "], [", '", "', "Letter", "+=b", "a = b # c, d"]


# ---------------------------------------------------------------- the output alone, or against the input

def _joined(text):
    return re.sub(r"\\\n *", "", text)


def check(data, output):
    text = data["text"]
    # kind 1, "Output": objects with exactly the keys shown, lists, strings and integers.
    if type(output) is not dict or set(output) != {"sections", "errors"}:
        return "not an object with the keys sections and errors"
    sections, errors = output["sections"], output["errors"]
    if type(sections) is not list or type(errors) is not list:
        return "sections or errors is not a list"
    for section in sections:
        if type(section) is not dict or set(section) != {"name", "fields"}:
            return "a section does not have exactly the keys name and fields"
        if type(section["name"]) is not str or type(section["fields"]) is not list:
            return "a section has a value of the wrong type"
        for field in section["fields"]:
            if type(field) is not dict or set(field) != {"key", "items"}:
                return "a field does not have exactly the keys key and items"
            if type(field["key"]) is not str or type(field["items"]) is not list:
                return "a field has a value of the wrong type"
            if any(type(item) is not str for item in field["items"]):
                return "an item is not a string"
    if any(type(number) is not int for number in errors):
        return "an error is not an integer"

    # kind 1, "Output": lowest first, each line once, and only lines of the file.
    lines = text.split("\n")
    if any(a >= b for a, b in zip(errors, errors[1:])):
        return "errors is not in rising order"
    if errors and not (1 <= errors[0] and errors[-1] <= len(lines)):
        return "an error is not the number of a line"
    for number in errors:
        # kind 1, "Lines": a joined line has the number of the first of its lines.
        if number > 1 and lines[number - 2].endswith("\\"):
            return f"line {number} goes on with the line before it, so it has no number of its own"
        # kind 1, "Errors": a blank line is no error, and a comment leaves a blank line.
        if lines[number - 1].strip(" ") == "" or lines[number - 1].lstrip(" ").startswith("#"):
            return f"line {number} is blank or a comment, not an error"

    joined = _joined(text)
    names = [section["name"] for section in sections]
    # kind 1, "Section headers": a name used again goes on with the earlier section.
    if len(set(names)) != len(names):
        return "two sections have the same name"
    # kind 1, "Output": the section of the empty name is first.
    if "" in names[1:]:
        return "the section without a name is not first"
    for section in sections:
        # kind 1, "Errors": the characters of a name; "Section headers": it stands between brackets in the file.
        if section["name"] and not re.fullmatch(NAME, section["name"]):
            return "a section has a name that is not allowed"
        if section["name"] and section["name"] not in joined:
            return "a section has a name that is not in the file"
        # kind 1, "Output": sections without keys are left out.
        if not section["fields"]:
            return "a section has no keys"
        keys = [field["key"] for field in section["fields"]]
        # kind 1, "Setting keys": a section has a key once.
        if len(set(keys)) != len(keys):
            return "a section has the same key twice"
        for field in section["fields"]:
            # kind 1, "Fields" and "Errors": lower case, and the characters of a key.
            if not re.fullmatch(r"[a-z0-9._-]+", field["key"]):
                return "a key is not allowed or not in lower case"
            if field["key"] not in joined.lower():
                return "a key is not in the file"
            # kind 1, "Setting keys": a key without items is not there.
            if not field["items"]:
                return "a key has no items"
            for item in field["items"]:
                # kind 1, "Fields": an item stands in the joined line, with each of its double quotes doubled.
                if item.replace('"', '""') not in joined:
                    return f"the item {item!r} is not in the file"

    # kind 2, "Fields": a line has at most one item more than it has commas, and needs a `=`.
    if sum(len(field["items"]) for section in sections for field in section["fields"]) > text.count(",") + text.count("="):
        return "there are more items than the file has room for"
    # kind 2, "Lines": a line is an error, a header or a field, so there are at least as many lines as these together.
    count = len(errors) + sum(map(bool, names)) + sum(len(section["fields"]) for section in sections)
    if count > sum(not line.endswith("\\") for line in lines) + lines[-1].endswith("\\"):
        return "there are more errors, sections and keys than lines"
    return None


# ---------------------------------------------------------------- making changed inputs

def _blocks(text):
    """The lines of the file, those that are joined together in one list."""
    blocks, going_on = [], False
    for line in text.split("\n"):
        if going_on:
            blocks[-1].append(line)
        else:
            blocks.append([line])
        going_on = line.endswith("\\")
    return blocks


def _spaces(rng, low=0):
    return " " * rng.choice([low, 1, 1, 2, 3])


def _mixed(rng, key):
    return rng.choice([key, key.upper(), key.lower(), key.capitalize()])


def _split(lines, rng):
    """Breaks one line in two with a backslash."""
    i = rng.randrange(len(lines))
    line = lines[i]
    places = [p for p in range(len(line) + 1) if line[p:p + 1] != " " and line[p - 1:p] != "\\"]
    if not places:
        return lines
    p = rng.choice(places)
    return lines[:i] + [line[:p] + "\\", " " * rng.choice([0, 1, 2, 4]) + line[p:]] + lines[i + 1:]


def _dress(lines, rng, chance=0.35):
    """The same line with a comment, spaces around it, or broken in two."""
    lines = list(lines)
    last = lines[-1]
    if rng.random() < chance and not last.endswith("\\") and (len(lines) == 1 or last.strip(" ")):
        even = "".join(lines).count('"') % 2 == 0
        note = rng.choice(NOTES + QUOTE_NOTES * 2 if even else NOTES)
        lines[-1:] = (last + " " + _spaces(rng) + note).split("\n")
    if rng.random() < chance / 2:
        lines[0] = _spaces(rng) + lines[0]
    if rng.random() < chance / 2 and not lines[-1].endswith("\\"):
        lines[-1] += _spaces(rng)
    while rng.random() < chance:
        lines = _split(lines, rng)
    return lines


def _write(items, rng):
    """A value that holds these items."""
    value = _spaces(rng)
    for i, item in enumerate(items):
        if i:
            value += rng.choice(["", " "]) + rng.choice([",", ",", ",", ",,", ", ,"]) + _spaces(rng)
        must = item == "" or item != item.strip(" ") or "," in item or '"' in item or " #" in item
        if must or rng.random() < 0.3:
            value += '"' + item.replace('"', '""') + '"'
        else:
            value = value.rstrip(" ") + item if item.startswith("#") else value + item
    value += rng.choice(["", "", "", ",", " , "])
    return value + " " if value.endswith("\\") else value


def _field(key, operator, items, rng):
    return _mixed(rng, key) + _spaces(rng) + operator + _write(items, rng)


def _some_items(rng):
    return [rng.choice(ITEMS) for _ in range(rng.choice([1, 2, 3, 4]))]


def _fresh(joined, rng, count, stems=("zq", "Z_q", "z.9", "z-q")):
    """Names that are nowhere in the file, in any case."""
    found, low, n = [], joined.lower(), rng.randrange(10)
    while len(found) < count:
        name = f"{rng.choice(stems)}{n}"
        n += 1
        if name.lower() not in low:
            found.append(name)
    return found


def _nothing(key, fresh, rng):
    """Lines that are allowed and have no effect."""
    kind = rng.randrange(8)
    if kind < 2:
        return ["" if kind else _spaces(rng)]
    if kind < 4:
        return (_spaces(rng) + rng.choice(NOTES + QUOTE_NOTES)).split("\n")
    if kind == 4:
        return ["\\", _spaces(rng) + "# note"]
    if kind < 7:
        return _dress([_mixed(rng, key) + _spaces(rng) + "+=" + rng.choice(["", " ", ",", " , ,"])], rng)
    return _dress([_field(fresh, "=", _some_items(rng), rng)], rng) + _dress([_mixed(rng, fresh) + " =" + rng.choice(["", " ,"])], rng)


def _respelled(lines, rng):
    """The same block written in another way."""
    first = lines[0]
    if len(lines) == 1:
        header, simple = HEADER.fullmatch(first), SIMPLE.fullmatch(first)
        if header:
            again = f"[{_spaces(rng)}{header[1]}{_spaces(rng)}]"
            return _dress([again], rng) + (_dress([f"[{header[1]}]"], rng) if rng.random() < 0.2 else [])
        if simple and rng.random() < 0.7:
            key, operator = simple[1], simple[2]
            items = [item.strip(" ") for item in simple[3].split(",") if item.strip(" ")]
            if items:
                before = []
                if operator == "=" and rng.random() < 0.5:
                    before = _dress([_mixed(rng, key) + rng.choice([" =", "=", " = old", " = , "])], rng)
                cut = rng.randint(1, len(items))
                after = _dress([_field(key, "+=", items[cut:], rng)], rng) if items[cut:] else []
                return before + _dress([_field(key, operator, items[:cut], rng)], rng) + after
    field = FIELD.match(first)
    if field:
        rest = first[field.end():]
        gap = _spaces(rng) if rest and rest[0] not in "#\\" else field[4]
        comma = rng.choice(["", "", ",", " ,"])
        first = _spaces(rng) + _mixed(rng, field[1]) + _spaces(rng) + field[3] + comma + gap + rest
    return _dress([first, *lines[1:]], rng)


def _bad(key, name, rng):
    """A line that breaks a rule."""
    return rng.choice([
        rng.choice([f"{key} 14", key, "= a", "+= a", f"{key} x = a", f"{key}/b = a", f"{key}+ = a", f"{key}++=a", f"{key} + = a",
                    f'"{key}" = a', f"{key}, b = a", f"{key} # = a", "]", f"{name}]", f"{key}: a", f"{key}* = a"]),
        f"{key} {rng.choice(['=', '+='])} " + rng.choice([
            '"a', 'a"', 'a "b"', '"a" b', '"a"b"', '"a""b', 'a, "b" "c"', '"a"#b', '"""', '"a\\""', 'b""', 'c, d"e"', '"a"x, c',
            'a, b"c, d"', '"a" "b, c"', '"a" ""', '"a # b"x', 'a, "b # c', 'a, "b, c', '"a"""b"', 'a"b"c', '"', 'c, "a" b, d']),
        rng.choice([f"[{name}", f"[{name} # ]", "[]", "[  ]", f"[{name}] x", f"[{name}]]", f"[[{name}]]", f"[{name} b]", f"[{name}/b]",
                    f'["{name}"]', f"[{name}]#x", f"[{name}] = a", f"[{name}], [{name}]", "[", f"[{name}+]", f"[{name},b]"]),
    ])


class _Changed:
    """A file being put together: blocks of the old one, and lines added between them."""

    def __init__(self):
        self.lines, self.old, self.moved, self.errors = [], 1, [], []

    def keep(self, block, instead=None):
        new = block if instead is None else instead
        self.lines += new
        self.old += len(block)
        if len(new) != len(block):
            self.moved.append([self.old, len(new) - len(block)])

    def add(self, lines, error=False):
        if error:
            self.errors.append(len(self.lines) + 1)
        self.lines += lines
        self.moved.append([self.old, len(lines)])

    def result(self, label, end="", **more):
        about = {"moved": self.moved, "errors": self.errors, **more}
        return f"{label} {json.dumps(about)}", {"text": "\n".join(self.lines) + end}


def changes(data, rng):
    text = data["text"]
    if text.endswith("\\"):
        text = text[:-1]  # "A backslash at the end of the last line of the file is only removed."
    blocks, joined = _blocks(text), _joined(text)
    headers = {i: match[1] for i, block in enumerate(blocks) if len(block) == 1 and (match := HEADER.fullmatch(block[0]))}
    names = list(dict.fromkeys(headers.values()))
    keys_of, section = {}, None
    for i, block in enumerate(blocks):
        section = headers.get(i, section)
        if match := FIELD.match(block[0]):
            keys_of.setdefault(section, []).append(match[1])
    keys = [key for some in keys_of.values() for key in some]
    fresh = _fresh(joined, rng, 6)

    made = [_spelling(blocks, keys, fresh, rng), _errors(blocks, keys, names, fresh, rng), _fields(blocks, headers, fresh, rng),
            _end(blocks, names, keys_of, joined, fresh, rng), _headers(blocks, names, fresh, rng)]
    made = [change for change in made if change and len(change[1]["text"]) <= LIMIT]
    rng.shuffle(made)
    return made


def _spelling(blocks, keys, fresh, rng):
    new = _Changed()
    for block in blocks:
        if rng.random() < 0.25:
            new.add(_nothing(rng.choice(keys + fresh[:1]), fresh[1], rng))
        new.keep(block, _respelled(block, rng) if rng.random() < 0.6 else None)
    return new.result("spelling", "\\" if rng.random() < 0.3 and not new.lines[-1].endswith("\\") else "")


def _errors(blocks, keys, names, fresh, rng):
    new = _Changed()
    places = [rng.randint(0, len(blocks)) for _ in range(rng.randint(3, 6))]
    for i in range(len(blocks) + 1):
        for _ in range(places.count(i)):
            line = _bad(rng.choice(keys or fresh), rng.choice(names or fresh), rng)
            new.add(_dress([line], rng, 0.25), error=True)
        if i < len(blocks):
            new.keep(blocks[i])
    return new.result("error lines")


def _fields(blocks, headers, fresh, rng):
    new, added = _Changed(), []
    places = [0, rng.randint(0, len(blocks)), *(i + 1 for i in rng.sample(sorted(headers), min(2, len(headers))))]
    for i in range(len(blocks) + 1):
        for _ in range(places.count(i)):
            key, items = fresh[len(added)], _some_items(rng)
            cut = rng.randint(1, len(items))
            new.add(_dress([_field(key, rng.choice(["=", "=", "+="]), items[:cut], rng)], rng))
            if items[cut:]:
                new.add(_dress([_field(key, "+=", items[cut:], rng)], rng))
            added.append([key.lower(), items, "" if i == 0 else headers.get(i - 1)])
        if i < len(blocks):
            new.keep(blocks[i])
    return new.result("new keys", added=added)


def _end(blocks, names, keys_of, joined, fresh, rng):
    new, steps = _Changed(), []
    for block in blocks:
        new.keep(block)
    chosen = [(name, False) for name in rng.sample(names, min(3, len(names)))]
    others = [name.swapcase() for name in names if name.swapcase() not in joined]
    chosen.append((rng.choice(others) if others else fresh[0], True))
    rng.shuffle(chosen)
    for name, is_new in chosen:
        key = rng.choice(keys_of.get(name, []) * 3 + fresh[1:2])
        kind = rng.choice(["set", "set", "add", "add", "remove"])
        items = [] if kind == "remove" else _some_items(rng)
        new.add(_dress([f"[{_spaces(rng)}{name}{_spaces(rng)}]"], rng, 0.2))
        new.add(_dress([_field(key, "+=" if kind == "add" else "=", items, rng)], rng, 0.2))
        steps.append([name, is_new, key.lower(), kind, items])
    return new.result("lines at the end", steps=steps)


def _headers(blocks, names, fresh, rng):
    start = re.compile(rf" *\[ *{NAME} *\]")
    first = next((i for i, block in enumerate(blocks) if start.match(_joined("\n".join(block)))), None)
    if first is None or len(blocks[first]) > 1 or not HEADER.fullmatch(blocks[first][0]):
        return None
    new, order = _Changed(), rng.sample(names, len(names))
    for i, block in enumerate(blocks):
        if i == first:
            for name in [*order, fresh[0]]:
                new.add(_dress([f"[{name}]"], rng, 0.1))
        new.keep(block)
    return new.result("headers in front", order=order)


# ---------------------------------------------------------------- the two outputs side by side

def _by_name(output):
    return {section["name"]: [(field["key"], field["items"]) for field in section["fields"]] for section in output["sections"]}


def compare(name, data, output, changed, changed_output):
    label, about = name.split(" {", 1)
    about = json.loads("{" + about)
    # kind 3, "Lines" and "Errors": lines keep their errors, and their numbers move by the lines added before them. An added
    # line that breaks a rule is an error, any other added line is not.
    moved = [number + sum(n for start, n in about["moved"] if start <= number) for number in output["errors"]]
    if changed_output["errors"] != sorted(moved + about["errors"]):
        return f"{label}: the errors {output['errors']} became {changed_output['errors']}"
    old, new = _by_name(output), _by_name(changed_output)

    if label == "spelling":
        # kind 3, "Lines", "Comments", "Fields", "Setting keys": breaking a line with a backslash, comments, blank lines, spaces
        # around parts, the case of a key, empty items, quotes around an item, `+=` without items, and setting a key anew
        # right before it is set, change nothing. Items may be moved to a `+=` line right after.
        if output["sections"] != changed_output["sections"]:
            return "the same file in another spelling has other sections"
    elif label == "error lines":
        # kind 3, "Errors": a line with an error has no effect at all, also not on the fields after a header with an error.
        if output["sections"] != changed_output["sections"]:
            return "added lines with an error changed the sections"
    elif label == "new keys":
        # kind 3, "Fields", "Setting keys", "Section headers": a key that is nowhere else is added with the items written there,
        # to the section of the header right before it, or to the empty name at the top. Nothing else changes.
        added = {key for key, _, _ in about["added"]}
        rest = [(section, [field for field in fields if field[0] not in added]) for section, fields in new.items()]
        if [(section, fields) for section, fields in rest if fields] != list(old.items()):
            return "adding new keys changed other keys"
        for key, items, section in about["added"]:
            places = [(where, field[1]) for where, fields in new.items() for field in fields if field[0] == key]
            if len(places) != 1 or places[0][1] != items:
                return f"the new key {key} does not have the items {items}"
            if section is not None and places[0][0] != section:
                return f"the new key {key} is not in the section {section!r}"
    elif label == "lines at the end":
        return _compare_end(about["steps"], old, new)
    elif label == "headers in front":
        # kind 3, "Output": sections are in the order in which the names first came up; a header alone adds no section.
        if old != new:
            return "headers without fields changed the fields"
        order = [section for section in about["order"] if section in old]
        rest = [section for section in old if section and section not in order]
        if list(new) != [""] * ("" in old) + order + rest:
            return "the sections are not in the order in which their names came up"
    return None


def _compare_end(steps, old, new):
    touched = {step[0] for step in steps}
    # kind 3, "Section headers": lines under a header change no other section.
    if any(old.get(section) != new.get(section) for section in {*old, *new} - touched):
        return "lines at the end changed another section"
    # kind 3, "Output": sections keep their order, and a name that is new in the file comes last.
    if [section for section in old if section in new] != [section for section in new if section in old]:
        return "lines at the end changed the order of the sections"
    last = [step[0] for step in steps if step[1] and step[0] in new]
    if last and list(new)[-len(last):] != last:
        return "a section with a new name is not the last one"
    for section, _, key, kind, items in steps:
        before, after = old.get(section, []), new.get(section, [])
        others = [field for field in before if field[0] != key]
        if kind == "add" and len(others) < len(before):
            # kind 3, "Setting keys": `+=` adds the items to the end of those the key has, and the key keeps its place.
            if after != [(k, had + items if k == key else had) for k, had in before]:
                return f"+= at the end did not just add {items} to {key}"
        elif kind == "remove":
            # kind 3, "Setting keys": `=` without items removes the key.
            if after != others:
                return f"= without items did not just remove {key}"
        # kind 3, "Setting keys": `=` drops the old items and makes the key the last one; `+=` on a key that isn't there too.
        elif after != others + [(key, items)]:
            return f"setting {key} at the end did not make it the last key with the items {items}"
    return None
