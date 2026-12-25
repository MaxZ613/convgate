"""The reference answer, and the check the graders use. Every input has exactly one answer."""
import string

NAME = set(string.ascii_letters + string.digits + "-_.")


def _joined(text):
    """(number, line) of every line after joining."""
    number, parts = 1, []
    for i, line in enumerate(text.split("\n"), 1):
        if parts:
            line = line.lstrip(" ")
        else:
            number = i
        more = line.endswith("\\")
        parts.append(line[:-1] if more else line)
        if not more:
            yield number, "".join(parts)
            parts = []
    if parts:
        yield number, "".join(parts)


def _outside(line, char):
    """The places of `char` outside quoted text."""
    quoted = False
    for i, c in enumerate(line):
        if c == '"':
            quoted = not quoted
        elif c == char and not quoted:
            yield i


def _without_comment(line):
    for i in _outside(line, "#"):
        if i == 0 or line[i - 1] == " ":
            return line[:i]
    return line


def _is_name(text):
    return text != "" and set(text) <= NAME


def _items(value):
    """The items of a value. Raises ValueError if one breaks the rules."""
    items, start = [], 0
    for end in [*_outside(value, ","), len(value)]:
        item = value[start:end].strip(" ")
        start = end + 1
        if item.startswith('"'):
            inner = item[1:-1].replace('""', "")
            if len(item) < 2 or not item.endswith('"') or '"' in inner:
                raise ValueError("bad quotes")
            items.append(item[1:-1].replace('""', '"'))
        elif '"' in item:
            raise ValueError("a quote inside an item")
        elif item:
            items.append(item)
    return items


def reference(data):
    sections = {"": {}}
    current = sections[""]
    errors = []
    for number, line in _joined(data["text"]):
        line = _without_comment(line).strip(" ")
        if not line:
            continue
        if line.startswith("["):
            name = line[1:-1].strip(" ")
            if line.endswith("]") and _is_name(name):
                current = sections.setdefault(name, {})
            else:
                errors.append(number)
            continue
        key, equals, value = line.partition("=")
        adding = key.endswith("+")
        key = (key[:-1] if adding else key).strip(" ").lower()
        try:
            items = _items(value)
        except ValueError:
            equals = ""
        if not equals or not _is_name(key):
            errors.append(number)
            continue
        if adding:
            if items:
                current.setdefault(key, []).extend(items)
        else:
            current.pop(key, None)
            if items:
                current[key] = items
    return {
        "sections": [
            {"name": name, "fields": [{"key": key, "items": items} for key, items in fields.items()]}
            for name, fields in sections.items() if fields
        ],
        "errors": errors,
    }


def _same(got, want):
    """Equal, with equal types all the way down. Goes only as deep as `want`."""
    if type(got) is not type(want):
        return False
    if type(want) is dict:
        return got.keys() == want.keys() and all(_same(got[key], want[key]) for key in want)
    if type(want) is list:
        return len(got) == len(want) and all(map(_same, got, want))
    return got == want


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not dict or output.keys() != expected.keys():
        return "not an object with the keys sections and errors"
    if not _same(output["errors"], expected["errors"]):
        return f"errors is not {expected['errors']}"
    if type(output["sections"]) is not list or len(output["sections"]) != len(expected["sections"]):
        return f"not a list of {len(expected['sections'])} sections"
    for i, (got, want) in enumerate(zip(output["sections"], expected["sections"])):
        if not _same(got, want):
            return f"section {i} is not {want}"
    return None
