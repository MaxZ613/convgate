"""Splits each line at its double quotes: every second piece is quoted text, the others are searched for # and commas."""

import string

ALLOWED = frozenset(string.ascii_letters + string.digits + "-_.")


def joined_lines(text):
    """Pairs of line number and joined line, built from the last line of the file to the first."""
    result = []
    following = ""
    physical = text.split("\n")
    for index in range(len(physical) - 1, -1, -1):
        line = physical[index]
        if line.endswith("\\"):
            line = line[:-1] + following.lstrip(" ")
            if result:
                result.pop()
        result.append((index + 1, line))
        following = line
    result.reverse()
    return result


def cut_comment(line):
    pieces = line.split('"')
    for index in range(0, len(pieces), 2):
        piece = pieces[index]
        at = 0 if index == 0 and piece.startswith("#") else piece.find(" #") + 1
        if at or (index == 0 and piece.startswith("#")):
            return '"'.join(pieces[:index] + [piece[:at]])
    return line


def is_name(text):
    return text != "" and ALLOWED.issuperset(text)


def split_items(value):
    pieces = value.split('"')
    if len(pieces) % 2 == 0:
        raise ValueError("a quote is left open")
    pieces[::2] = [piece.replace(",", "\n") for piece in pieces[::2]]
    items = []
    for item in '"'.join(pieces).split("\n"):
        item = item.strip(" ")
        if item.startswith('"'):
            if len(item) < 2 or not item.endswith('"'):
                raise ValueError("text after the closing quote")
            parts = item[1:-1].split('""')
            if any('"' in part for part in parts):
                raise ValueError("single quote in quoted text")
            items.append('"'.join(parts))
        elif '"' in item:
            raise ValueError("quote in plain text")
        elif item:
            items.append(item)
    return items


def solve(data):
    names = [""]
    fields = {"": []}  # per section a list of [key, items]
    section = ""
    errors = []

    for number, whole in joined_lines(data["text"]):
        line = cut_comment(whole).strip(" ")
        if line == "":
            continue
        try:
            if line.startswith("["):
                name = line[1:-1].strip(" ")
                if not line.endswith("]") or not is_name(name):
                    raise ValueError("bad header")
                if name not in fields:
                    names.append(name)
                    fields[name] = []
                section = name
                continue
            key, equals, value = line.partition("=")
            adding = key.endswith("+")
            if adding:
                key = key[:-1]
            key = key.strip(" ").lower()
            if not equals or not is_name(key):
                raise ValueError("bad key")
            items = split_items(value)
        except ValueError:
            errors.append(number)
            continue

        known = fields[section]
        place = next((i for i, field in enumerate(known) if field[0] == key), None)
        if adding and not items:
            continue
        if adding and place is not None:
            known[place][1] += items
            continue
        if place is not None:
            del known[place]
        if items:
            known.append([key, items])

    sections = []
    for name in names:
        if fields[name]:
            sections.append({"name": name, "fields": [{"key": k, "items": i} for k, i in fields[name]]})
    return {"sections": sections, "errors": errors}
