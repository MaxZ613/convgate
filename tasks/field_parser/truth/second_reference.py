"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

The grammar is one set of patterns. The result is read off the full list of settings, last ones first, per key.
Each part of a list of items takes all it can and never gives any back (`*+`, `?+`): what may follow an item can't belong to it,
so there is one way to read a line, and a long line with an error fails at once.
"""
import json
import re

NAME = r"[A-Za-z0-9._-]+"
QUOTED = r'"(?:[^"]|"")*+"'
PLAIN = r'[^", ](?:[^",]*[^", ])?'
ITEM = rf" *+(?:{QUOTED}|{PLAIN})?+ *+"
BEFORE_COMMENT = re.compile(r'(?:"[^"]*"|(?<! )(?<!^)#|[^#])*')
HEADER = re.compile(rf"\[ *({NAME}) *\]")
FIELD = re.compile(rf"({NAME}) *(\+?)=((?:{ITEM},)*+{ITEM})")
FILLED = re.compile(rf"{QUOTED}|{PLAIN}")


def _lines(text):
    """{number of its first line: the joined line}"""
    lines = dict(enumerate(text.split("\n"), 1))
    for number in sorted(lines, reverse=True):  # from the end, so that what is joined on is complete
        if lines[number].endswith("\\"):
            lines[number] = lines[number][:-1] + lines.pop(number + 1, "").lstrip(" ")
    return dict(sorted(lines.items()))


def _statements(text):
    """(number, section, key, adding, items), with key None for a header and section None for an error."""
    section = ""
    for number, line in _lines(text).items():
        line = BEFORE_COMMENT.match(line).group().strip(" ")
        header, field = HEADER.fullmatch(line), FIELD.fullmatch(line)
        if header:
            section = header[1]
            yield number, section, None, False, []
        elif field:
            items = [i[1:-1].replace('""', '"') if i[0] == '"' else i for i in FILLED.findall(field[3])]
            yield number, section, field[1].lower(), field[2] == "+", items
        elif line:
            yield number, None, None, False, []


def _value(settings):
    """(when the key got its place, its items) from all (when, adding, items) of one key."""
    place, items = None, []
    for when, adding, more in settings:
        if not adding:
            place, items = when, more
        elif not items:
            place, items = (when, more) if more else (place, items)
        else:
            items = items + more
    return place, items


def reference(data):
    statements = list(_statements(data["text"]))
    names = list(dict.fromkeys(["", *(s[1] for s in statements if s[1] is not None)]))
    sections = []
    for name in names:
        own = [s for s in statements if s[1] == name and s[2] is not None]
        values = {key: _value([(s[0], s[3], s[4]) for s in own if s[2] == key]) for key in {s[2] for s in own}}
        filled = sorted((place, key, items) for key, (place, items) in values.items() if items)
        if filled:
            sections.append({"name": name, "fields": [{"key": key, "items": items} for _, key, items in filled]})
    return {"sections": sections, "errors": [s[0] for s in statements if s[1] is None]}


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"
