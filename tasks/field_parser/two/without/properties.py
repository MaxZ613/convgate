"""Properties of a right answer that need no reference answer. The kinds are those of BRIEF.md."""
import json
import re

NAME = re.compile(r"[A-Za-z0-9._-]+")
HEADER = re.compile(r"\[([A-Za-z0-9._-]+)\]")
FIELD = re.compile(r"([A-Za-z0-9._-]+) *\+?= *[A-Za-z0-9\"]")
LIMIT = 20_000


def _groups(text):
    """The lines of the file, those that are continued together with the ones that follow: [(number of the first, lines)]."""
    groups, going_on = [], False
    for number, line in enumerate(text.split("\n"), 1):
        if going_on:
            groups[-1][1].append(line)
        else:
            groups.append((number, [line]))
        going_on = line.endswith("\\")
    return groups


def _join(lines):
    parts = [line if i == 0 else line.lstrip(" ") for i, line in enumerate(lines)]
    return "".join(part[:-1] if part.endswith("\\") else part for part in parts)


# ---------------------------------------------------------------- one output

def check(data, output):
    # Kind 1, shape: "Objects have exactly the keys shown. Numbers are integers".
    if type(output) is not dict or set(output) != {"sections", "errors"}:
        return "not an object with the keys sections and errors"
    sections, errors = output["sections"], output["errors"]
    if type(sections) is not list or type(errors) is not list:
        return "sections or errors is not a list"
    if any(type(number) is not int for number in errors):
        return "an error is not an integer"
    for section in sections:
        if type(section) is not dict or set(section) != {"name", "fields"}:
            return "a section does not have exactly the keys name and fields"
        if type(section["name"]) is not str or type(section["fields"]) is not list:
            return "a section with a name or fields of the wrong type"
        for field in section["fields"]:
            if type(field) is not dict or set(field) != {"key", "items"}:
                return "a field does not have exactly the keys key and items"
            if type(field["key"]) is not str or type(field["items"]) is not list:
                return "a field with a key or items of the wrong type"
            if any(type(item) is not str for item in field["items"]):
                return "an item is not a string"

    groups = _groups(data["text"])
    lines = [_join(group) for _, group in groups]
    whole = "\n".join(lines)
    lower = whole.lower()

    # Kind 1, order and no repeats: "the numbers of the lines with an error, lowest first".
    if any(a >= b for a, b in zip(errors, errors[1:])):
        return "errors is not in rising order"
    # Kind 1, bounds: "A joined line has the number of the first of its lines", and a blank line is skipped.
    allowed = {number for (number, _), line in zip(groups, lines) if line.strip(" ") and not line.lstrip(" ").startswith("#")}
    if not set(errors) <= allowed:
        return "an error at a line that is blank, a comment, the rest of a joined line or not in the file"

    # Kind 1, no repeats: a header with a name used before goes on with the earlier section.
    names = [section["name"] for section in sections]
    if len(set(names)) != len(names):
        return "a section comes twice"
    # Kind 1, order: "with the section of the empty name first".
    if "" in names[1:]:
        return "the section of the empty name is not first"
    for section in sections:
        name, fields = section["name"], section["fields"]
        # Kind 1, names that occur in the input, and what names may hold.
        if name and not (NAME.fullmatch(name) and re.search(r"\[ *" + re.escape(name) + r" *\]", whole)):
            return f"no header has the name {name!r}"
        # Kind 1, length: "Sections that have no keys at the end of the file are left out".
        if not fields:
            return "a section without keys"
        # Kind 1, no repeats: a section has a key once.
        keys = [field["key"] for field in fields]
        if len(set(keys)) != len(keys):
            return "a key comes twice in a section"
        for field in fields:
            key, items = field["key"], field["items"]
            # Kind 1, names that occur in the input: keys "are turned into lower case", and what keys may hold.
            if not NAME.fullmatch(key) or key != key.lower() or key not in lower:
                return f"{key!r} can't be a key"
            # Kind 1, length: a key set to no items is removed.
            if not items:
                return "a key without items"
            for item in items:
                # Kind 1, items occur in the input: as they are, or in quotes with each double quote doubled. Only a quoted
                # item can be empty, have spaces at its ends, or hold a comma, a double quote or a # after a space.
                quoted = '"' + item.replace('"', '""') + '"'
                special = item == "" or item != item.strip(" ") or "," in item or '"' in item or " #" in item
                if quoted not in whole and (special or item not in whole):
                    return f"the item {item!r} is not in the text"

    # Kind 1, bounds: each key needs a line with an equals sign, which is no error, and each item an equals sign or a comma.
    wrong = set(errors)
    fields = [line for (number, _), line in zip(groups, lines) if "=" in line and number not in wrong]
    if sum(len(section["fields"]) for section in sections) > len(fields):
        return "more keys than fields"
    if sum(len(field["items"]) for section in sections for field in section["fields"]) > sum(1 + line.count(",") for line in fields):
        return "more items than the fields have room for"
    return None


# ---------------------------------------------------------------- changes

def changes(data, rng):
    text = data["text"]
    made = [_same_meaning(text, rng), _wrong_lines(text, rng), _new_sections(text, rng), _edits(text, rng)]
    return [(f"{kind} {json.dumps(facts)}", {"text": new}) for kind, facts, new in made if len(new) <= LIMIT]


def _fresh(text, rng, start):
    """A name that is not in the text, in upper or lower case."""
    lower = _join_all(text).lower()
    while True:
        name = f"{start}{rng.randrange(10_000)}"
        if name.lower() not in lower:
            return name


def _join_all(text):
    return "\n".join(_join(lines) for _, lines in _groups(text))


def _other_case(rng, key):
    return rng.choice([key, key, key.upper(), key.capitalize()])


def _known(text):
    """Keys in plain fields, by the plain header above them: {name: [key, ...]}. Only a choice of places to change."""
    known, name = {}, None
    for _, lines in _groups(text):
        if len(lines) > 1:
            continue
        if header := HEADER.fullmatch(lines[0]):
            name = header[1]
            known.setdefault(name, [])
        elif name is not None and (field := FIELD.match(lines[0])):
            key = field[1].lower()
            if key in known[name]:
                known[name].remove(key)
            known[name].append(key)
    return known


def _put_in(text, rng, count, make):
    """Puts new lines between the lines of the file. Returns the new text, {old number: new number} and the numbers of the new."""
    groups = _groups(text)
    slots = len(groups) + (not text.endswith("\\"))
    chosen = sorted(rng.randrange(slots) for _ in range(count))
    out, moved, new = [], {}, []
    key = name = None
    for i in range(len(groups) + 1):
        while chosen and chosen[0] == i:
            chosen.pop(0)
            new.append(len(out) + 1)
            out += make(key, name)
        if i < len(groups):
            number, lines = groups[i]
            moved[number] = len(out) + 1
            out += lines
            if header := HEADER.fullmatch(lines[0]):
                name = header[1]
            elif field := FIELD.match(lines[0]):
                key = field[1]
    return "\n".join(out), moved, new


# In these lines @ is a key of the file, ~ the name of a section of the file, ? a key that is not in the file, | the end of a line.
NOTHING = ["", "   ", "# note", '  # "note', "#@ = v", "# @ = v", "#[~]", " # [~]", "# note \\|@ = v", "# note\\|\\|  [~]", "\\|", "  \\|  # note",
           "\\|  @ +=", "@ +=", "@ += , ,", "@ += # v", "@+=,", "? +=", "? =", "? = ,", "? = # v", "? +=   # v", "? = v|? =", '? += "", v|?=']

WRONG = [
    "[]", "[ ]", "[", "[~", "[~] v", "[~]]", "[[~]]", "[~ v]", "[~]# note", "[~ # note]", '["~"]', "[~!]", "[~/v]", "[~] = v", "[~, v]", "[~\\|/v]",
    "[~\\|", "@", "@ v", "= v", "+= v", "=", "@ v = v", "v @ = v", "@! = v", '"@" = v', "@ + = v", "@ ++= v", "@+ = v", "@: v", "@# = v", "@ # = v",
    "v]", ",", '""', '@ = "v', '@ = v"', '@ = v "w"', '@ = "v" w', '@ = "v" "w"', '@ = "v"w"x"', '@ = "', '@ = """', '@ = v, "w"# note',
    '@ = 5" # note', '@ += w, "v', '@ += w, "v" x', '@ += w, v"x"', '@ = , "v"", w', '@ = "v # w', "v \\|  @ = v", '@ = "v\\|w', "@ \\|v",
    'v, "@ = w"', '? = v, "w" x', '? += v, w"', "@* += v", "@\\ = v",
]


def _fill(rng, line, key, name, fresh):
    line = line.replace("@", _other_case(rng, key or "k")).replace("~", name or "s").replace("?", fresh)
    return line.split("|")


def _respelled(rng, lines):
    """The same line in another writing."""
    lines = list(lines)
    whole = _join(lines)
    header = whole.lstrip(" ").startswith("[")
    even = whole.count('"') % 2 == 0
    first = lines[0]
    if header:
        # "without spaces at its start and end"
        if "[" in first and rng.random() < 0.4:
            first = first.replace("[", "[  ", 1)
        lines[0] = first
        if "#" not in whole and lines[-1].endswith("]") and rng.random() < 0.4:
            lines[-1] = lines[-1][:-1] + " ]"
    elif "=" in first:
        place = first.index("=")
        before, after = first[:place], first[place + 1:]
        plus = "+" if before.endswith("+") else ""
        before = before[:len(before) - len(plus)]
        if rng.random() < 0.5:  # "Keys are not case-sensitive"
            before = before.swapcase()
        if rng.random() < 0.3:  # "Spaces at the start and end of the key are removed"
            before += "  "
        if rng.random() < 0.3:  # "Items with nothing in them are left out"
            after = "," + after
        elif after[:1].isalnum() and rng.random() < 0.3:  # "Spaces at the start and end of each item are removed"
            after = "  " + after
        lines[0] = before + plus + "=" + after
    if rng.random() < 0.3:  # "Spaces at the start and end of what remains are removed"
        lines[0] = "  " + lines[0]
    if not lines[-1].endswith("\\"):
        if not header and "=" in whole and even and rng.random() < 0.3:  # "Items with nothing in them are left out"
            lines[-1] += rng.choice([",", " , ,"])
        # The spaces at the start of a continued line go, so a comment there needs something before its space.
        if (len(lines) == 1 or lines[-1].strip(" ")) and rng.random() < 0.4:  # a # after a space, outside quoted text, starts a comment
            lines[-1] += rng.choice([" # note", "  #", " # a, b = c", " # x]", " # [y] # z"] + ([' # "a', ' # "a", "b"'] if even else []))
        elif rng.random() < 0.3:
            lines[-1] += "   "
    if rng.random() < 0.35:  # "The backslash and the spaces at the start of the next line are removed"
        i = rng.randrange(len(lines))
        line = lines[i]
        places = [p for p in range(len(line)) if line[p] != " " and line[p - 1:p] != "\\"]
        if places:
            place = rng.choice(places)
            lines[i:i + 1] = [line[:place] + "\\", " " * rng.choice([0, 1, 4]) + line[place:]]
    return lines


def _same_meaning(text, rng):
    fresh = _fresh(text, rng, "n")
    out, moved = [], {}
    for number, lines in _groups(text):
        moved[number] = len(out) + 1
        out += _respelled(rng, lines)
    new, again, _ = _put_in("\n".join(out), rng, rng.randint(5, 10), lambda key, name: _fill(rng, rng.choice(NOTHING), key, name, fresh))
    if not new.endswith("\\") and rng.random() < 0.6:
        new += "\\"  # "A backslash at the end of the last line of the file is only removed"
    return "same meaning", {"moved": [[old, again[place]] for old, place in moved.items()]}, new


def _wrong_lines(text, rng):
    fresh = _fresh(text, rng, "n")
    lines = rng.sample(WRONG, 26)
    new, moved, numbers = _put_in(text, rng, len(lines), lambda key, name: _fill(rng, lines.pop(), key, name, fresh))
    return "wrong lines", {"moved": list(moved.items()), "wrong": numbers}, new


PLAIN = ["a4", "Red", "red", "north  side", "C:\\tmp", "a=b", "= z", "x#y", "#fc0", "[v]", "b]", "it's", "+", "10", "007", "\\n", "a\\ b", "k += v", "-1.50"]
PIECES = ["a", "B", " ", "  ", ",", ", ", "#", " # ", '"', '""', "=", " += ", "[", "]", "\\", "x y", "'", "7"]


def _items(rng, least=1):
    """Items, and a value that lists them as the spec says they are written."""
    items, value = [], ""
    for i in range(rng.randint(least, 5)):
        if i:
            value += rng.choice([",", ", ", " , ", ",,", ", ,  "])
        if rng.random() < 0.4:
            item = rng.choice(PLAIN)
            if item.startswith("#"):  # not a comment, as long as no space comes before it
                value = value.rstrip(" ")
            value += item
        else:
            item = "".join(rng.choice(PIECES) for _ in range(rng.choice([0, 1, 2, 3, 5, 7])))
            value += '"' + item.replace('"', '""') + '"'
        items.append(item)
    return items, value


def _line(rng, key, operator, value):
    """A field with this value, in one of the writings the spec allows."""
    space = "" if value.startswith("#") else rng.choice(["", " ", "  "])
    line = _other_case(rng, key) + rng.choice(["", " "]) + operator + space + value
    line += rng.choice(["", "", "", " # note", ' # "a', ",", " , # b, c"])
    if rng.random() < 0.35:
        place = rng.choice([p for p in range(1, len(line)) if line[p] != " " and line[p - 1] != "\\"])
        line = line[:place] + "\\\n" + "   " + line[place:]
    return line


def _at_end(text, lines):
    # After a backslash at the end of the file, an empty line ends the joined line.
    return text + ("\n" if text.endswith("\\") else "") + "\n" + "\n".join(lines)


def _new_sections(text, rng):
    one = _fresh(text, rng, rng.choice(["s", "s.", "_-s"]))
    two = one.upper()  # "Names are case-sensitive"
    keys = rng.sample(["paper", "x-1", "a.b", "7", "_", "size", "-", "user_name"], 6)
    fields = []
    for key in keys:
        items, value = _items(rng)
        fields.append((key, items, _line(rng, key, rng.choice(["=", "=", "+="]), value)))
    # The same key in both sections, and the first section is gone on with after the second.
    parts = [fields[:2], fields[1:2] + fields[2:4], fields[4:]]
    if rng.random() < 0.5:
        parts = [[], parts[1], fields[:1] + fields[4:]]
    lines = []
    for name, part in zip([one, two, one], parts):
        lines += [rng.choice([f"[{name}]", f"[ {name} ]", f"  [{name}]  # note ]"])] + [line for _, _, line in part]
    if rng.random() < 0.5:
        lines[-1] += "\\"
    added = [{"name": name, "fields": [{"key": key, "items": items} for key, items, _ in part]}
             for name, part in ((one, parts[0] + parts[2]), (two, parts[1]))]
    return "new sections", {"added": added}, _at_end(text, lines)


def _edits(text, rng):
    front = _fresh(text, rng, "n")
    items, value = _items(rng)
    facts = {"front": {"key": front, "items": items}, "edits": []}
    top = _line(rng, front, "=", value)
    facts["down"] = 1 + top.count("\n")
    lines, known = [], _known(text)
    kinds = ["set", "add", "clear", "set", "add", "new"]
    rng.shuffle(kinds)
    for kind in kinds if known else []:
        name = rng.choice([name for name in known if len(known[name]) > 1] or list(known))
        keys = known[name]
        key = front if kind == "new" or not keys else rng.choice(keys[:-1] or keys)
        operator = "+=" if kind == "add" else "="
        items, value = ([], rng.choice(["", " ", ",", " # v"])) if kind == "clear" else _items(rng)
        lines += [f"[{name}]", _line(rng, key, operator, value) if value.strip(" ,") and kind != "clear" else key + operator + value]
        facts["edits"].append([name, key, operator, items])
    return "edits", facts, _at_end(top + "\n" + text, lines) if lines else top + "\n" + text


# ---------------------------------------------------------------- two outputs

def compare(name, data, output, changed, changed_output):
    kind, facts = name[:name.index("{") - 1], json.loads(name[name.index("{"):])
    before, after = output["sections"], changed_output["sections"]
    if kind == "same meaning":
        # Kind 3, a change with no effect: other spaces, comments, case of keys, empty items and continued lines, blank lines, "+="
        # without items, and removing a key that is not there. The errors stay with their lines.
        if _moved(output, facts) != changed_output["errors"]:
            return "errors did not stay with their lines, though only the writing changed"
        if before != after:
            return "sections changed, though only the writing did"
    elif kind == "wrong lines":
        # Kind 3, lines added: "A line with an error has no effect at all", and errors holds its number.
        if sorted(_moved(output, facts) + facts["wrong"]) != changed_output["errors"]:
            return "errors is not the earlier ones and the added wrong lines"
        if before != after:
            return "wrong lines had an effect on the sections"
    elif kind == "new sections":
        # Kind 3, lines added at the end: sections with new names come last, in the order in which the names came up, and hold
        # the items that were written into them. Nothing else changes.
        if output["errors"] != changed_output["errors"]:
            return "new sections at the end changed the errors"
        if after != before + facts["added"]:
            return "the new sections at the end are not the only change, or not as written"
    elif kind == "edits":
        return _compare_edits(output, facts, changed_output)
    return None


def _moved(output, facts):
    moved = dict(facts["moved"])
    return [moved.get(number, -1) for number in output["errors"]]


def _compare_edits(output, facts, changed_output):
    # Kind 3, one line added at the front: every number goes up by the lines it takes.
    if [number + facts["down"] for number in output["errors"]] != changed_output["errors"]:
        return "errors did not move down with their lines"
    # Kind 3, a field with a new key added at the front: "Fields before the first header belong to a section whose name is the empty
    # string", which comes first; the key is the first of it.
    order = [section["name"] for section in output["sections"]]
    fields = {section["name"]: [(field["key"], field["items"]) for field in section["fields"]] for section in output["sections"]}
    if "" not in fields:
        order.insert(0, "")
    fields[""] = [(facts["front"]["key"], facts["front"]["items"])] + fields.get("", [])
    # Kind 3, fields added at the end, under a header used before: "=" drops the items the key had and makes it the last one, "="
    # without items removes it, "+=" adds to the end of its items and it keeps its place, or works like "=" if it isn't there.
    unplaced = set()  # sections that had no keys: the earlier output does not show their place, so it is left open
    for name, key, operator, items in facts["edits"]:
        if name not in fields:
            unplaced.add(name)
        old = fields.get(name, [])
        if operator == "+=" and any(other == key for other, _ in old):
            fields[name] = [(other, had + items if other == key else had) for other, had in old]
        else:
            fields[name] = [(other, had) for other, had in old if other != key] + ([(key, items)] if items else [])
    after = {section["name"]: [(field["key"], field["items"]) for field in section["fields"]] for section in changed_output["sections"]}
    if after != {name: had for name, had in fields.items() if had}:
        return "the added fields did not have just the effect that the spec gives them"
    if [name for name in order if fields[name]] != [s["name"] for s in changed_output["sections"] if s["name"] not in unplaced]:
        return "the added fields changed the order of the sections"
    return None
