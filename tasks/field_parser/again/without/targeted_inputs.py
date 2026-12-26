"""Targeted inputs: settings files full of the places where the rules of spec.md matter."""

SECTIONS = ["main", "Main", "tray-1", "net.lan", "a_b", "7"]
KEYS = ["paper", "size", "mode", "x-1", "u.v"]

# Items that need no quotes. None has a "#" at its start or after a space.
PLAIN = [
    "a4", "letter", "Red", "10", "007", "true", "north side", "two  spaces", "x#y", "c#", "k=v", "p += q", "=", "+",
    "[main]", "]", "it's", "'one", "two'", ";semi", "C:\\tmp", "\\n", "a\\ b", "back\\", "a:b", "//x", "-", "a+", "%d", "x\\#y",
]
# What stands inside the quotes, before its double quotes are doubled.
QUOTED = [
    "", "", " ", " padded ", "a, b", ",", "x # y", "# z", " #", 'say "hi"', '"', '""', '", "', '" # "', 'a","b', '"x', 'y"',
    "k = v", "[main]", "dir\\", '\\"', "Plain", "two  spaces", " , ", "it's", 'one "two", # three',
]
COMMENTS = ["# note", "#", "#x", '# say "hi', "# a, b", "# k = v", "# ]", "## [main]", '# "', "# it's = 1, 2"]

# K is replaced by a key and S by the name of a section.
ERRORS = [
    'K = "open', 'K = "', 'K = "a" b', 'K = a "b"', 'K = "a"b"', 'K = """', 'K = new, "a"b', 'K += new, x"y', 'K = "a" "b"',
    'K = "a""', 'K = "it\\"s"', 'K = "a"# x', 'K = "open # x', 'K += "a" b, new', '"K" = new', "K x = new", "K", "K: new", "= new",
    "+= new", "K + = new", "K ++= new", "K* = new", "K, mode = new", "K# = new", "K # = new", "K/x = new", "K+x = new", "new, K",
    "[]", "[ ]", "[S x]", "[S", "S]", "[S]]", "[[S]]", "[S]x", "[S]#x", "[S] = new", "[K = new]", '["S"]', "[S#]", "[S #]", "[S,x]",
    "[", "]", "[S/x]", "[K = 1", "[S] [S]", '[S] "x"', "[S];x",
    'K = "a\\\n  b', "K\\\n   = new, \"", "[S\\\n x y]", "K \\\n  mode = new", "K\\\n[S]", "K = new\\\n\"x\"",
]
# Lines in which the joining decides what the rest means.
JOINED = [
    "K = red\\\n   # blue", "K = red \\\n   # blue, green", "# off \\\n   K = new", "K = new # off \\\n , more", "K = new, \\\n",
    "K = new,\\\n   \\\n  more", "K = one\\\n   two", "K = one \\\n   two", 'K = "one \\\n   two", x', 'K = "one\\\n   # two"',
    "K = new,\\\n[S]", "[S\\\n   ]", "[\\\nS]", "K +\\\n= new", "K \\\n+= new", "K =\\\n  new", "\\\nK = new", "  \\\n   # K = new",
    "\\\n", "K = one\\ \n# x", "K = a \\ ", "K=\\\n #x", "K = a, \\\n # b", '# "\\\n  K = "new"', "K\\\n = new", "K\\\n+=\\\n  new",
    "K = new\\\n\n[S]", "K +=\\\n  \\\n  new, \"\"",
]


def generate(rng):
    """One input. `rng` is a random.Random."""
    kind = rng.random()
    if kind < 0.02:
        text = _large(rng)
    elif kind < 0.1:
        text = _file(rng, rng.randint(0, 8))
    else:
        text = _file(rng, rng.randint(20, 40))
    return {"text": text}


def _file(rng, size):
    sections, keys = rng.sample(SECTIONS, 4), rng.sample(KEYS, 4)
    if rng.random() < 0.6:
        sections[:2] = "main", "Main"
    lines = []
    for _ in range(size):
        lines += _split(rng, _entry(rng, sections, keys))
    if rng.random() < 0.3:
        lines.append(f"{rng.choice(keys)} += last" + rng.choice(["\\", " \\", ", \\", "\\\n   \\"]))
    elif rng.random() < 0.5:
        lines.append("")
    return "\n".join(lines)


def _entry(rng, sections, keys):
    kind = rng.random()
    if kind < 0.05:
        return rng.choice(["", "", "   ", rng.choice(COMMENTS), "  " + rng.choice(COMMENTS)])
    if kind < 0.17:
        space = rng.choice(["", "", " ", "  "])
        return _end(rng, rng.choice(["", "", "  "]) + f"[{space}{rng.choice(sections)}{rng.choice(['', space])}]")
    if kind < 0.42:
        entry = rng.choice(ERRORS if kind < 0.30 else JOINED)
        names = {"K": _case(rng, rng.choice(keys)), "S": rng.choice(sections)}
        return "".join(names.get(char, char) for char in entry)
    return _field(rng, rng.choice(keys))


def _field(rng, key):
    operator = "+=" if rng.random() < 0.4 else "="
    line = rng.choice(["", "", "", "  "]) + _case(rng, key) + rng.choice(["", " ", " ", "  "]) + operator
    if rng.random() < 0.17:
        return _end(rng, line + rng.choice(["", " ", ",", " , ,"]))
    if rng.random() < 0.08:
        return line + rng.choice(["#fc0", "# x", "#a, b", " #fc0", " x,#y", " x, #y"])
    items = [_item(rng) for _ in range(rng.choice([1, 1, 2, 2, 3, 4]))]
    if rng.random() < 0.15:
        items.insert(rng.randint(0, len(items)), "")
    return _end(rng, line + rng.choice(["", " ", " ", "  "]) + rng.choice([",", ", ", ", ", " , "]).join(items))


def _item(rng):
    if rng.random() < 0.5:
        return rng.choice(PLAIN)
    return '"' + rng.choice(QUOTED).replace('"', '""') + '"'


def _case(rng, key):
    return rng.choice([key, key, key.upper(), key.title()])


def _end(rng, line):
    kind = rng.random()
    if kind < 0.15:
        line += rng.choice([" ", "  "]) + rng.choice(COMMENTS)
    elif kind < 0.25:
        line += "  "
    return line + " " if line.endswith("\\") else line


def _split(rng, entry):
    """The lines of an entry. Sometimes one of them is broken in two with a backslash."""
    lines = entry.split("\n")
    if rng.random() < 0.15:
        i = rng.randrange(len(lines))
        line = lines[i]
        at = rng.randint(0, len(line))
        if line[max(at - 1, 0):at] != "\\":
            lines[i:i + 1] = [line[:at] + "\\", rng.choice(["", " ", "    "]) + line[at:]]
    return lines


def _large(rng):
    kind = rng.randrange(3)
    if kind == 0:
        return _file(rng, rng.randint(150, 400))
    if kind == 1:  # one line made of very many
        return "size = 1\n" + "paper = a,\\\n" + "  b,\\\n" * rng.randint(1100, 2000) + "c\nbad\nmode = x"
    return "paper = " + ", ".join(_item(rng) for _ in range(rng.randint(500, 1200))) + " # end\nbad\nmode = x"
