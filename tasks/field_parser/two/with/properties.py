"""What must hold for every right answer, without a reference answer."""

import json
import re

NAME = re.compile(r"[A-Za-z0-9._-]+")
FIELD = re.compile(r"( *)([A-Za-z0-9._-]+)( *)(\+?=)(.*)")
HEADER = re.compile(r" *\[ *([A-Za-z0-9._-]+) *\](.*)")
PLAIN_SET = re.compile(r" *([A-Za-z0-9._-]+) *=[A-Za-z0-9 ,]*")
LIMIT = 20_000
VALUES = ["a4", "A4", "a4", "dark  blue", "a#b", "#fff", "x, y", "", '"', 'say "hi"', " pad ", "c # d", "C:\\tmp", "b\\", "p=q",
          "[z]", "+=", "it's", 'a","b', "#", "10", " ", '"q"', "x += y"]
REMARKS = ["# note", "#", "# a, b = c", "# [x]", "#x # y"]


def unfolded(text):
    """The text with its continued lines put together."""
    text = re.sub(r"\\\n *", "", text)
    return text[:-1] if text.endswith("\\") else text


# ---- facts about one output

def check(data, output):
    # Kind 1. Output: objects have exactly the keys shown.
    if type(output) is not dict or set(output) != {"sections", "errors"}:
        return "the output does not have exactly the keys sections and errors"
    sections, errors = output["sections"], output["errors"]
    if type(sections) is not list or type(errors) is not list:
        return "sections or errors is not a list"
    lines, text = data["text"].split("\n"), unfolded(data["text"])
    lower = text.lower()

    # Kind 1. Output: errors holds line numbers, lowest first, each line once.
    if any(type(n) is not int or not 1 <= n <= len(lines) for n in errors):
        return "errors has something that is not the number of a line"
    if any(a >= b for a, b in zip(errors, errors[1:])):
        return "errors is not in rising order"
    for n in errors:
        # Kind 1. Lines: a joined line has the number of the first of its lines.
        if n > 1 and lines[n - 2].endswith("\\"):
            return f"line {n} continues another line, so no error has its number"
        # Kind 1. Errors: a blank line is not an error.
        if not lines[n - 1].strip(" ") or lines[n - 1].lstrip(" ").startswith("#"):
            return f"line {n} is blank and can't be an error"

    names = []
    for i, section in enumerate(sections):
        if type(section) is not dict or set(section) != {"name", "fields"}:
            return "a section does not have exactly the keys name and fields"
        name, fields = section["name"], section["fields"]
        # Kind 1. Errors: what names may hold; Output: the section of the empty name comes first.
        if type(name) is not str or not (NAME.fullmatch(name) or name == "" and i == 0):
            return f"{name!r} can't be the name of section {i}"
        # Kind 1. Section headers: names are taken from the text, case included.
        if name not in text:
            return f"the section name {name!r} is not in the text"
        names.append(name)
        # Kind 1. Output: sections without keys are left out.
        if type(fields) is not list or not fields:
            return f"section {name!r} has no fields"
        keys = []
        for field in fields:
            if type(field) is not dict or set(field) != {"key", "items"}:
                return "a field does not have exactly the keys key and items"
            key, items = field["key"], field["items"]
            # Kind 1. Fields: keys are in lower case; Errors: what keys may hold.
            if type(key) is not str or not NAME.fullmatch(key) or key != key.lower() or key not in lower:
                return f"{key!r} can't be a key"
            keys.append(key)
            # Kind 1. Setting keys: a key without items is not kept.
            if type(items) is not list or not items:
                return f"key {key!r} has no items"
            for item in items:
                if type(item) is not str:
                    return "an item is not a string"
                # Kind 1. Fields and Comments: an item stands in the text, and inside quotes if it could not stand there without.
                quoted = '"' + item.replace('"', '""') + '"'
                bare = item and item == item.strip(" ") and not any(part in item for part in ('"', ",", " #"))
                if (item if bare else quoted) not in text:
                    return f"the item {item!r} does not stand in the text like that"
        # Kind 1. Setting keys: a section has a key once.
        if len(set(keys)) < len(keys):
            return f"section {name!r} has a key twice"
    # Kind 1. Section headers: a name used again goes on with the earlier section.
    if len(set(names)) < len(names):
        return "a section is listed twice"

    # Kind 2. Lines, Fields: every key, named section and error needs a line of its own, every item a comma or an equals sign.
    count = sum(len(section["fields"]) for section in sections)
    if count + len(errors) + sum(name != "" for name in names) > text.count("\n") + 1:
        return "there are more keys, sections and errors than lines"
    if sum(len(f["items"]) for s in sections for f in s["fields"]) > text.count(",") + text.count("="):
        return "there are more items than the text has places for"
    return None


# ---- changes with a known effect

def changes(data, rng):
    text = data["text"]
    made = [_layout(text, rng), _lines(text, rng), _set(text, rng), _new(text, rng)]
    return [(f"{name} {json.dumps(info)}", {"text": "\n".join(lines)}) for name, info, lines in filter(None, made)
            if sum(map(len, lines)) + len(lines) - 1 <= LIMIT]


def _starts(lines):
    """The places in `lines` where a line starts that does not continue another."""
    return [i for i in range(len(lines)) if i == 0 or not lines[i - 1].endswith("\\")]


def _any_case(rng, word):
    return rng.choice([word, word.upper(), word.capitalize(), word.swapcase()])


def _layout(text, rng):
    """Spaces, comments, empty items, the case of keys and line breaks that the spec says make no difference."""
    lines = text.split("\n")
    for i in _starts(lines):
        if not lines[i].endswith("\\"):
            lines[i] = _dressed(lines[i], rng)
    result, added = [], []
    for number, line in enumerate(lines, 1):
        places = [p for p in range(len(line) + 1) if line[p:p + 1] != " " and line[max(p - 1, 0):p] != "\\"]
        special = [p for p in places if set(line[max(p - 1, 0):p + 1]) & set(' "#=,[]+')]
        cuts = set()
        if places and rng.random() < 0.6:
            cuts = {rng.choice(special if special and rng.random() < 0.6 else places) for _ in range(rng.randint(1, 3))}
        last = 0
        for p in sorted(cuts):
            result.append((" " * rng.randint(0, 3) if last else "") + line[last:p] + "\\" if p else "\\")
            added.append(number)
            last = p
        result.append((" " * rng.randint(0, 3) if cuts else "") + line[last:])
    if not result[-1].endswith("\\") and rng.random() < 0.5:
        result[-1] += "\\"
    return "layout", {"added": added}, result


def _dressed(line, rng):
    quotes, remark = '"' in line, "#" in line
    field, header = FIELD.fullmatch(line), HEADER.fullmatch(line)
    if field:
        before, key, _, operator, value = field.groups()
        if not quotes:
            value = re.sub(",", lambda _: rng.choice([",", " ,", ",,", "  , ,"]), value)
            if not remark:
                value += rng.choice(["", ",", " , "])
        if not value.startswith("#"):
            value = " " * rng.randint(0, 2) + value
        line = before + _any_case(rng, key) + " " * rng.randint(0, 2) + operator + value
    elif header:
        line = f"[{' ' * rng.randint(0, 2)}{header[1]}{' ' * rng.randint(0, 2)}]{header[2]}"
    line = " " * rng.choice([0, 0, 1, 3]) + line
    if rng.random() < 0.5:
        return line + " " + rng.choice(REMARKS if quotes else [*REMARKS, '# it"s', '# "a, b"'])
    return line + " " * (line.endswith("\\") or rng.choice([0, 0, 2]))


def _seen(text):
    """Names and keys that stand in the text: [(section, [key, ...]), ...]. Only for choosing what to change."""
    seen, name = {}, ""
    for line in unfolded(text).split("\n"):
        if header := HEADER.fullmatch(line):
            name = header[1]
            seen.setdefault(name, [])
        elif (field := FIELD.fullmatch(line)) and field[2].lower() not in seen.setdefault(name, []):
            seen[name].append(field[2].lower())
    return seen


def _fresh(text, rng, start):
    """A name that does not stand in the text, in any case."""
    lower = unfolded(text).lower()
    while True:
        name = start + rng.choice("-_.") + str(rng.randint(0, 999)) + rng.choice(["", "q", "-", ".x"])
        if name not in lower:
            return name


def _lines(text, rng):
    """New lines that have no effect, except that some are errors."""
    lines, seen = text.split("\n"), _seen(text)
    sections = [name for name in seen if name] or ["tray"]
    keys = sorted({key for some in seen.values() for key in some}) or ["paper"]
    fresh = _fresh(text, rng, "none")
    places = _starts(lines) + ([] if lines[-1].endswith("\\") else [len(lines)])
    put = {}
    for place in rng.sample(places, min(len(places), rng.randint(4, 8))):
        k, s = _any_case(rng, rng.choice(keys)), rng.choice(sections)
        nothing = [[""], ["  "], ["# " + k + " = b"], ['  # it"s'], [f"{k} +="], [f"{k} += , ,"], [f"{k}+= # b"],
                   ["# b \\", f"  {k} = b"], ["\\", ""], [" \\", "  # b"], [f"# [{s}]"], [f"{k} \\", " +\\", "="]]
        wrong = [[k], [f"{k} b"], ["= b"], ["+= b"], [f"{k} b = c"], [f"{k} + = b"], [f"{k} ++= b"], [f'"{k}" = b'], [f"{k}! = b"],
                 [f"{k} # = b"], [f"{k}# = b"], [f'{k} = a"b'], [f'{k} = "a'], [f'{k} = "a" b'], [f'{k} = "a"b"'],
                 [f'{k} = "a""'], [f'{k} = b, "a" "b", c'], [f'{k} += b, a"'], [f'{k} = "'], [f'{k} += c, a "b, c"'],
                 [f"[{s}"], ["[]"], ["[ ]"], [f"[{s} b]"], [f"[{s}] b"], [f"[{s}/]"], [f'["{s}"]'], [f"[[{s}]]"], [f"[{s}] = b"],
                 [f"[{s} # ]"], [f"[{s}]#"], [f"[{fresh}"], [f"{k} \\", "  b\\", "c"], [f"{k} = b, \\", '  "a'], [f"[{s} \\", "b]"],
                 [f"{k}\\", " "]]
        after = HEADER.fullmatch(lines[place]) if place < len(lines) else None
        before = HEADER.fullmatch(lines[place - 1]) if place - 1 in places else None
        plain = PLAIN_SET.fullmatch(lines[place]) if place < len(lines) else None
        block, error = (rng.choice(wrong), True) if rng.random() < 0.6 else (rng.choice(nothing), False)
        if rng.random() < 0.4:
            if after and not after[2].strip(" "):
                block, error = [f"[{fresh}]"], False
            elif before and not before[2].strip(" "):
                block, error = [f"[ {before[1]} ]"], False
            elif plain:
                block, error = [f"{plain[1]} = b, c"], False
        put[place] = block, error
    result, added, errors = [], [], []
    for i in range(len(lines) + 1):
        if i in put:
            block, error = put[i]
            if error:
                errors.append(len(result) + 1)
            added += [i] * len(block)
            result += block
        result += lines[i:i + 1]
    return "lines", {"added": added, "errors": errors}, result


def _written(items, rng):
    """`items` as the value of a field."""
    value = ""
    for i, item in enumerate(items):
        value += "," * (i > 0) + rng.choice(["", "", " ,"])
        bare = item and item == item.strip(" ") and not any(part in item for part in ('"', ",", " #"))
        if bare and rng.random() < 0.8:
            value += ("" if item[0] == "#" else " " * rng.randint(0, 2)) + item
        else:
            value += " " * rng.randint(0, 2) + '"' + item.replace('"', '""') + '"'
        value += " " * rng.randint(0, 2)
    value += rng.choice(["", "", ",", ' # it"s, b', " # b"])
    return value + " " * value.endswith("\\")


def _some(rng):
    return [rng.choice(VALUES) for _ in range(rng.choice([1, 2, 3, 4]))]


def _ended(text):
    """The lines of the text, so that a new line can follow."""
    lines = text.split("\n")
    return lines + [""] * lines[-1].endswith("\\")


def _set(text, rng):
    """At the end of the file, one section is opened again and some of its keys are set, added to or removed."""
    seen = {name: keys for name, keys in _seen(text).items() if name}
    if not seen:
        return None
    name = rng.choice([n for n in seen if len(seen[n]) > 1] or [n for n in seen if seen[n]] or list(seen))
    keys = rng.sample(seen[name], min(3, len(seen[name])))
    keys.append(_fresh(text, rng, "key"))
    kinds = ["=", "+=", rng.choice(["remove", "again", "="])]
    rng.shuffle(kinds)
    kinds.append(rng.choice(["=", "+="]))
    lines, steps = _ended(text) + [f"[{name}]"], []
    for key, kind in zip(keys, kinds[-len(keys):] if len(keys) > 2 else kinds):
        items, word = _some(rng), _any_case(rng, key)
        if kind in ("remove", "again"):
            lines.append(word + rng.choice([" =", "=", " = ,", " = # b"]))
        if kind == "remove":
            items = []
        else:
            operator = "+=" if kind == "again" else kind
            lines.append(word + " " * rng.randint(0, 1) + operator + _written(items, rng))
        steps.append(["=" if kind != "+=" else "+=", key, items])
    return "set", {"name": name, "steps": steps}, lines


def _new(text, rng):
    """A new first line with a new key, and new sections at the end of the file."""
    key, name = _fresh(text, rng, "first"), _fresh(text, rng, "part")
    other, gone = name.capitalize(), _fresh(text, rng, "gone")
    front, one, two, more = _some(rng), _some(rng), _some(rng), _some(rng)
    lines = [_any_case(rng, key) + rng.choice([" =", "+="]) + _written(front, rng)] + _ended(text)
    lines += [f"[{other}"]
    errors = [len(lines)]
    lines += [f"[ {name} ] # b", f"[{gone}]", "k-1 = b", "K-1 =", f"[{other}]", "B.2 +=" + _written(one, rng),
              "a_1 =" + _written(two, rng), f"[{name}]", "7=" + _written(more, rng)]
    if rng.random() < 0.5:
        lines += [f"{key} \\", "  b"]
        errors.append(len(lines) - 1)
    if rng.random() < 0.5:
        lines[-1] += "" if lines[-1].endswith("\\") else "\\"
    return "new", {"front": [key, front], "errors": errors, "sections": [
        [name, [["7", more]]], [other, [["b.2", one], ["a_1", two]]]]}, lines


# ---- what the changes must do to the output

def compare(name, data, output, changed, changed_output):
    kind, _, info = name.partition(" ")
    info = json.loads(info)
    old = [(s["name"], [(f["key"], f["items"]) for f in s["fields"]]) for s in output["sections"]]
    new = [(s["name"], [(f["key"], f["items"]) for f in s["fields"]]) for s in changed_output["sections"]]
    errors, new_errors = output["errors"], changed_output["errors"]

    if kind in ("layout", "lines"):
        # Kind 3. layout: Lines (breaks), Comments, Section headers and Fields (spaces, case of keys, items with nothing in them)
        # say that none of this makes a difference.
        # Kind 3. lines: Errors (an error has no effect at all), Comments (blank lines are skipped), Setting keys (+= without items
        # changes nothing, = drops the items a key had), Section headers (a name used before goes on), Output (no keys, left out).
        if new != old:
            return f"{kind}: the sections changed, but nothing that counts did"
        # Kind 3. Lines: numbers count the lines as they stand in the file, so new lines move the later ones.
        moved = [n + sum(place < n for place in info["added"]) for n in errors]
        if new_errors != sorted(moved + info.get("errors", [])):
            return f"{kind}: the errors are not the old ones, moved, and the new ones"
        return None

    if kind == "set":
        # Kind 3. Setting keys: = drops the items and makes the key the last one, without items it removes the key;
        # += adds to the end and the key keeps its place. Section headers: a name used before goes on.
        fields = dict(next((fields for title, fields in old if title == info["name"]), []))
        for operator, key, items in info["steps"]:
            if operator == "+=":
                fields[key] = fields.get(key, []) + items
            else:
                fields.pop(key, None)
                if items:
                    fields[key] = items
        if next((fields for title, fields in new if title == info["name"]), []) != list(fields.items()):
            return "set: the keys set at the end of the file don't have the stated effect on their section"
        # Kind 3. Section headers: fields belong to the section of the header before them, so the others stay as they were.
        if [s for s in new if s[0] != info["name"]] != [s for s in old if s[0] != info["name"]]:
            return "set: another section changed"
        # Kind 3. Output: sections stay in the order in which the names first came up.
        both = {title for title, _ in old} & {title for title, _ in new}
        if [t for t, _ in new if t in both] != [t for t, _ in old if t in both]:
            return "set: the sections changed places"
        # Kind 3. Lines: nothing before the new lines moved, and none of the new ones is an error.
        return "set: the errors changed" if new_errors != errors else None

    # Kind 3. Section headers: fields before the first header belong to the empty name. Setting keys: a new key comes after the
    # ones set before it. Output: sections in the order in which the names first came up, so new names come last.
    first = dict(old).get("", [])
    key, items = info["front"]
    expected = [("", [(key, items), *first]), *[s for s in old if s[0]]]
    if new[:len(expected)] != expected:
        return "new: a new first key and new sections at the end changed something else"
    if new[len(expected):] != [(title, [tuple(field) for field in fields]) for title, fields in info["sections"]]:
        return "new: the new sections don't follow the old ones as they were added"
    # Kind 3. Lines: one new first line moves every number by one. Errors: a line with an error is listed.
    return "new: the errors are not the old ones, moved, and the new ones" if new_errors != [n + 1 for n in errors] + info[
        "errors"] else None
