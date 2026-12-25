"""Regular expressions: one for continued lines, one that finds the comment, one that reads the items from left to right."""

import re

CONTINUED = re.compile(r"\\\n *")
QUOTED_OR_COMMENT = re.compile(r'"[^"]*"|(?:^|(?<= ))#')
HEADER = re.compile(r"\[ *([A-Za-z0-9._-]+) *\]")
FIELD = re.compile(r"([A-Za-z0-9._-]+) *(\+?=)(.*)")
ITEM = re.compile(r' *(?:"((?:[^"]|"")*+)"|([^",]*)) *(,|$)')


def without_comment(line):
    for match in QUOTED_OR_COMMENT.finditer(line):
        if match[0] == "#":
            return line[: match.start()]
    return line


def read_items(value):
    """The items of a value, or None if the value breaks a rule."""
    items, position = [], 0
    while True:
        match = ITEM.match(value, position)
        if match is None:
            return None
        quoted, plain, separator = match.groups()
        if quoted is not None:
            items.append(quoted.replace('""', '"'))
        elif plain.strip(" "):
            items.append(plain.strip(" "))
        if not separator:
            return items
        position = match.end()


def solve(data):
    text = data["text"]
    if text.endswith("\\"):
        text = text[:-1]
    # A zero character marks each join, so that the lines can still be counted.
    lines = CONTINUED.sub("\0", text).split("\n")

    sections = {"": {}}
    current = sections[""]
    errors = []
    number = 1
    for raw in lines:
        here = number
        number += 1 + raw.count("\0")
        line = without_comment(raw.replace("\0", "")).strip(" ")
        if not line:
            continue
        if line[0] == "[":
            header = HEADER.fullmatch(line)
            if header:
                current = sections.setdefault(header[1], {})
            else:
                errors.append(here)
            continue
        field = FIELD.fullmatch(line)
        items = read_items(field[3]) if field else None
        if items is None:
            errors.append(here)
            continue
        key = field[1].lower()
        if field[2] == "+=":
            if items:
                current.setdefault(key, []).extend(items)
        else:
            current.pop(key, None)
            if items:
                current[key] = items

    return {
        "sections": [
            {"name": name, "fields": [{"key": key, "items": items} for key, items in keys.items()]}
            for name, keys in sections.items()
            if keys
        ],
        "errors": errors,
    }
