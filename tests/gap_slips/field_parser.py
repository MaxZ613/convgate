"""Made-up slips for the gaps of field_parser: each is the first reference with a few lines changed."""
from pathlib import Path

SOURCE = (Path(__file__).parents[2] / "tasks" / "field_parser" / "check.py").read_text(encoding="utf-8")
SPLIT = '''        key, equals, value = line.partition("=")
        adding = key.endswith("+")
        key = (key[:-1] if adding else key).strip(" ").lower()
'''


def _slip(name, split):
    assert SOURCE.count(SPLIT) == 1
    space = {}
    exec(SOURCE.replace(SPLIT, split), space)
    solve = space["reference"]
    solve.__name__ = name
    return solve


looks_for_plus_first = _slip("looks_for_plus_first", '''        adding = "+=" in line
        key, equals, value = line.partition("+=" if adding else "=")
        key = key.strip(" ").lower()
''')
adds_if_plus_anywhere = _slip("adds_if_plus_anywhere", '''        key, equals, value = line.partition("=")
        adding = "+=" in line
        key = key.removesuffix("+").strip(" ").lower()
''')
splits_at_the_last = _slip("splits_at_the_last", '''        key, equals, value = line.rpartition("=")
        adding = key.endswith("+")
        key = (key[:-1] if adding else key).strip(" ").lower()
''')


def has_long_error(data):
    """Whether a line with an error has 40 commas or more, and 10 items or more that are only spaces."""
    space = {}
    exec(SOURCE, space)
    errors = space["reference"](data)["errors"]
    lines = [line.split(",") for number, line in space["_joined"](data["text"]) if number in errors]
    return any(len(items) > 40 and sum(not item.strip(" ") for item in items) >= 10 for items in lines)


SLIPS = {"plus_in_value": [looks_for_plus_first, adds_if_plus_anywhere, splits_at_the_last]}
REACHES = {"long_error": has_long_error}
