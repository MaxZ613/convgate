"""The edge grader's inputs: what a careful tester takes from spec.md. See docs/briefs/s3b-before-the-bugs.md.

Edges:
- empty: no text at all, or only blank lines
- joined: a line continued on the next one, which starts with spaces
- joined-twice: a line made of three or more lines
- joined-number: an error after a joined line, or in one
- joined-comment: a comment that ends in a backslash, so that the next line is part of it
- joined-quote: quoted text that runs over the join
- joined-hash-space: a `#` at the start of the next line, joined after a space
- joined-hash-text: the same, joined directly after another character
- backslash-last: a backslash at the end of the last line of the file
- backslash-inside: a backslash that is not the last character of its line, a space after it included
- hash-after-space: a comment after a field or header
- hash-inside: a `#` directly after another character
- hash-quoted: a `#` after a space in quoted text
- hash-indented: a comment line that starts with spaces
- header-spaces: spaces around the name in a header
- header-comment: a comment after a header
- header-bad: a header without its `]`, without a name or with a name that is not allowed, and a field after it
- header-again: a section that is continued later
- header-case: names of sections that differ only in case
- section-late: a section that gets its first key only after a later section did
- before-header: a field before the first header
- key-case: the same key in different cases
- key-bad: a key that is empty or not allowed
- no-equals: a line without `=`
- equals-again: another `=` or `+=` in the value
- plus-apart: a space between `+` and `=`
- item-empty: nothing between two commas, or after the last one
- item-quoted-empty: `""` as an item
- item-comma: a comma in quoted text
- item-spaces: spaces at the ends of quoted text
- item-doubled: two double quotes for one
- item-bad: text beside quoted text, a quote that is not closed, or a single one inside
- set-again: a key that is set again after another key of its section
- set-none: a key removed by a line without items
- set-back: a removed key that comes back
- add-place: `+=` on a key that is not the last one
- add-new: `+=` on a key that the section doesn't have
- add-none: `+=` without items
- error-on-key: a line with an error for a key that has items
- large: 60 or more lines
"""

SECTIONS = ["tray", "Tray", "x-1", "net.lan", "_", "7"]
KEYS = ["paper", "Paper", "PAPER", "size", "Size", "a.b-c_1", "9"]
ITEMS = [
    "a4", "b5", "two words", "a#b", "#fff", "C:\\tmp", "x=1", "y+=2", "[z]", "\\ d",
    '""', '"a, b"', '" a "', '"a # b"', '"say ""hi"""', '""""', '"x=1"', '" "', '"back\\slash"', '","',
]
BAD_ITEMS = ['"a" b', 'a "b"', '"open', '"a"b"', '"', '"a, b', '5"', '"a""', '"""']
BAD_HEADERS = ["[tray", "[]", "[  ]", "[my tray]", "[tray] x", "[tray]]", "[tray] = 1", "[a/b]"]
BAD_FIELDS = [
    "= 1", "+= 1", "my key = 1", "paper + = 1", "paper++=1", "paper", "two words", "size: a4", '"paper" = 1', "tray]",
]
COMMENTS = ["# note", "#", "   # indented", '# "open', "#paper = 1", "# [tray]"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    kind = rng.random()
    if kind < 0.05:
        return {"text": rng.choice(["", "\n", "   ", "\n  \n", "\\", "# only a comment"])}
    count = rng.randint(60, 90) if kind < 0.1 else rng.randint(3, 14)
    keys, sections = rng.sample(KEYS, 4), rng.sample(SECTIONS, 2) + rng.choice([[], ["Tray", "tray"]])
    lines = []
    while len(lines) < count:
        lines += _lines(rng, keys, sections)
    text = "\n".join(lines) + rng.choice(["", "", "\n", " \\", "\\", "\n\\"])
    return {"text": text if not text.split("\n")[-1].endswith("\\\\") else text[:-1]}


def _lines(rng, keys, sections):
    """One or more physical lines that belong together."""
    kind = rng.random()
    if kind < 0.07:
        return [rng.choice(COMMENTS + ["", "  "])]
    if kind < 0.22:
        space = rng.choice(["", "", " ", "  "])
        name, other = rng.choice(sections), rng.choice(sections)
        header = rng.choice(["", "", "  "]) + f"[{space}{name}{space}]" + rng.choice(["", "", " # note", "  "])
        if rng.random() < 0.7:
            return [header]
        # A section that is still empty when the next one starts, and gets its key afterwards.
        return [header, f"[{other}]", f"{rng.choice(keys)} = a4", f"[{name}]", _field(rng, keys)]
    if kind < 0.29:
        return [rng.choice(BAD_HEADERS), _field(rng, keys)]
    if kind < 0.36:
        return [rng.choice(BAD_FIELDS)]
    if kind < 0.44:
        key = rng.choice(keys)
        return [f"{key} = {rng.choice(['a4, ', ''])}{rng.choice(BAD_ITEMS)}"]
    if kind < 0.60:
        return _joined(rng, keys)
    return [_field(rng, keys)]


def _field(rng, keys):
    operator = rng.choice(["=", " = ", " =", "+=", " += ", " +="])
    items = [rng.choice(ITEMS) for _ in range(rng.choice([0, 0, 1, 1, 2, 3]))]
    if rng.random() < 0.2:
        items.insert(rng.randint(0, len(items)), "")
    comma = rng.choice([",", ", ", " , "])
    line = rng.choice(["", "", " "]) + rng.choice(keys) + operator + comma.join(items)
    return line + rng.choice(["", "", "", " # note", "#tag", "  ", ' # "', "\\ "])


def _joined(rng, keys):
    """Lines that end in a backslash, up to one that doesn't."""
    key = rng.choice(keys)
    return rng.choice([
        [f"{key} = a4, \\", "    b5, \\", "  c6"],
        [f"{key} = a\\", "   b\\", "", "size = 1"],
        [f"{key} \\", f"+= {rng.choice(ITEMS)}"],
        [f"{key} +\\", "  = a4"],
        [f'{key} = "one \\', '    two", three'],
        [f'{key} = "one\\', '    # two", three'],
        [f"{key} = a4 \\", "  # note"],
        [f"{key} = a4\\", "  # note"],
        [f"{key} = a4\\", "#5, b5 \\", "   \\", "#6"],
        [f"# note \\", f"{key} = a4"],
        [f"{key} = a4 # note\\", f"  {key} = b5", f"{key} += c6"],
        ["[tr\\", "  ay]"],
        ["\\", "\\", f"  {key} = a4"],
        [f"{key} = a4, \\", '  "open', "no field"],
        ["no \\", "  field \\", "  here", "nor here"],
    ])
