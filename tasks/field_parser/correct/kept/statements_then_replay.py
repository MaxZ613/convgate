"""Reads every line into a statement with a small cursor class first, then works out each key from its own statements."""

from collections import defaultdict
from itertools import count

NAME_CHARACTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_."


class BadLine(Exception):
    pass


class Cursor:
    def __init__(self, text):
        self.text = text
        self.at = 0

    def peek(self):
        return self.text[self.at] if self.at < len(self.text) else ""

    def take(self, character):
        if self.peek() != character:
            return False
        self.at += 1
        return True

    def take_while(self, wanted):
        start = self.at
        while self.at < len(self.text) and wanted(self.text[self.at]):
            self.at += 1
        return self.text[start : self.at]

    def spaces(self):
        self.take_while(lambda c: c == " ")

    def name(self):
        self.spaces()
        name = self.take_while(lambda c: c in NAME_CHARACTERS)
        if not name:
            raise BadLine
        self.spaces()
        return name

    def quoted(self):
        parts = []
        while True:
            parts.append(self.take_while(lambda c: c != '"'))
            if not self.take('"'):
                raise BadLine
            if not self.take('"'):
                return "".join(parts)
            parts.append('"')

    def items(self):
        found = []
        while True:
            self.spaces()
            if self.take('"'):
                found.append(self.quoted())
                self.spaces()
            else:
                plain = self.take_while(lambda c: c not in ',"').rstrip(" ")
                if plain:
                    found.append(plain)
            if not self.peek():
                return found
            if not self.take(","):
                raise BadLine


def logical_lines(text):
    pending, first = None, 0
    for number, line in enumerate(text.split("\n"), 1):
        if pending is None:
            pending, first = "", number
        else:
            line = line.lstrip(" ")
        if line.endswith("\\"):
            pending += line[:-1]
        else:
            yield first, pending + line
            pending = None
    if pending is not None:
        yield first, pending


def strip_comment(line):
    inside = False
    before = " "
    for position, character in enumerate(line):
        if character == '"':
            inside = not inside
        elif character == "#" and before == " " and not inside:
            line = line[:position]
            break
        before = character
    return line.strip(" ")


def parse(line):
    """("section", name) or (key, operator, items)."""
    cursor = Cursor(line)
    if cursor.take("["):
        name = cursor.name()
        if not cursor.take("]") or cursor.peek():
            raise BadLine
        return "section", name
    key = cursor.name().lower()
    operator = "+=" if cursor.take("+") else "="
    if not cursor.take("="):
        raise BadLine
    return key, operator, cursor.items()


def final_state(statements):
    """The place and the items of a key after all its statements; items may be empty."""
    place, items = 0, []
    for moment, operator, new in statements:
        if operator == "=" or not items:
            place, items = moment, list(new)
        else:
            items += new
    return place, items


def solve(data):
    errors = []
    statements = {"": defaultdict(list)}
    section = ""
    clock = count(1)
    for number, line in logical_lines(data["text"]):
        line = strip_comment(line)
        if not line:
            continue
        try:
            statement = parse(line)
        except BadLine:
            errors.append(number)
            continue
        if len(statement) == 2:
            section = statement[1]
            statements.setdefault(section, defaultdict(list))
        else:
            key, operator, items = statement
            statements[section][key].append((next(clock), operator, items))

    sections = []
    for name, keys in statements.items():
        states = sorted((*final_state(history), key) for key, history in keys.items())
        fields = [{"key": key, "items": items} for _, items, key in states if items]
        if fields:
            sections.append({"name": name, "fields": fields})
    return {"sections": sections, "errors": errors}
