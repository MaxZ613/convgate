"""Settings files that are dense in the places where the rules of spec.md meet."""

SECTIONS = ["tray", "Tray", "net.lan", "scan-1", "A_b", "0"]
KEYS = ["paper", "size", "x-1", "user_name", "a.b", "7", "mode", "label", "speed", "dpi", "-", "font"]
PLAIN = ["a4", "Red", "north  side", "C:\\tmp", "a=b", "x#y", "[v]", "it's", "+", "10", "007", "b]", "= z", "a4", "\\n", "k += v"]
QUOTED = ["", " ", "a, b", "x # y", ' "', '""', 'say "hi"', "  pad  ", "#", ",", "a = b", "[tray]", "Main tray", "\\", 'a", b', 'z" # w', "a4"]
NOTES = [" # note", "   # a, b", ' # say "hi', " # x = 1 ]", ' # "q" # r', " #", " ##"]

# @ is a key, ~ the name of a section, and | the end of a line.
FIELDS = [
    "@ = a\\|    , b, c", "@ = a\\|    # b", "@ = a \\|  # b", '@ = "a \\|   b", c', "@ = v # note \\|size = 9", "@\\|  = v, w",
    "@ = v \\|  \\|   w", "@ = v,\\||@ += w", "@ +\\|= v", '@ = "a\\| # b"',
    "@ = #v", "@ =#v", "@ = u,#v", "@ = u, #v", '@ = "a # b", c', '@ = "a" # "b', '@ = "a"" # b", c', "@ = u#v # w", "@ = u # v # w",
    '@ = "a""b"', '@ = """"', '@ = """a""", b', '@ = "a"", b"', '@ = "a,b",,c,', '@ = "", v', '@ = ""', '@ += ""', "@ = , v, , w",
    "@ = u = v", "@ == v", "@ =+ v", "@=v", "@+=v,w", "   @   +=   v  ,  w   ", "@ = v +", "@ = [u], w]", "@ = \\\\u, v\\ ",
    '@ = "  a  ",  b  ', "@ = u  v", "@ = 'a, b'", "@ = v, v", "@ += z, y", "@ += x", "@ = Q", "@ = a\\, b",
    "@ =", "@ += ", "@ = ,", "@ += , ,", "@ = # v", "@ += # v", "@ =", "@ += u, v",
]
HEADERS = ["[~]", "[ ~ ]", "  [~]  ", "[~] # note", "[~]   # x]", "[~\\|  ]", "[\\| ~]", "[~]"]
SKIPPED = ["", "   ", "# note", '  # "note', "#@ = v", "#[~]", "# note \\|@ = v", "\\|", "  \\|  # note", "# a\\|b\\|[~]"]
ERRORS = [
    "[]", "[ ]", "[~", "[~] v", "[~]]", "[[~]]", "[a b]", "[~]# note", "[~ # note]", '["~"]', "[~!]", "[~] = v", "[~\\|/a]", "[",
    "@", "@ v", "= v", "+= v", "@ b = v", "@! = v", '"@" = v', "@ + = v", "@ ++= v", "@+ = v", "@: v", "@# = v", "@ # = v", "~]", ",",
    '@ = "v', '@ = v"', '@ = v "w"', '@ = "v" w', '@ = "v" "w"', '@ = "v"w"x"', '@ = "', '@ = """', '@ = u, "v"# note', '@ = 5" # note',
    '@ += w, "v', '@ += w, "v" x', '@ = , "v"", w', '@ = "v # w', "b \\|  @ = v", '@ = "v\\|w', "@ \\|v", 'v, "@ = w"',
]


def generate(rng):
    """One input. `rng` is a random.Random."""
    size = rng.random()
    if size < 0.02:
        return {"text": _long(rng)}
    sections = rng.sample(SECTIONS, rng.randint(2, 4))
    keys = rng.sample(KEYS, rng.randint(4, 8))
    lines = []
    for _ in range(4 if size < 0.05 else 1):
        lines += _block(rng, sections, keys)
    text = "\n".join(lines).replace("|", "\n")
    end = rng.random()
    if end < 0.2:
        text += "\n"
    elif end < 0.55:
        text += "\n" + rng.choice(["last = v", "last += v, w", "last = v, ", "[~", "last"]).replace("~", sections[0]) + "\\"
    return {"text": text}


def _block(rng, sections, keys):
    fields = rng.sample(FIELDS, rng.randint(9, 16))
    errors = rng.sample(ERRORS, rng.randint(2, 7))
    skipped = rng.sample(SKIPPED, rng.randint(1, 4))
    middle = fields + errors + skipped + [None] * rng.randint(3, 8)
    rng.shuffle(middle)
    lines = []
    for line in middle:
        if line is None:
            lines.append(_field(rng))
        else:
            lines.append(line)
    for _ in range(rng.randint(4, 8)):
        lines.insert(rng.randint(rng.choice([0, 3]), len(lines)), rng.choice(HEADERS))
    return [_fill(rng, line, sections, keys) for line in lines]


def _fill(rng, line, sections, keys):
    key = rng.choice(keys)
    way = rng.random()
    key = key.upper() if way < 0.15 else key.capitalize() if way < 0.3 else key
    return line.replace("@", key).replace("~", rng.choice(sections))


def _field(rng):
    items = []
    for _ in range(rng.randint(1, 4)):
        if rng.random() < 0.5:
            items.append(rng.choice(PLAIN))
        else:
            items.append('"' + rng.choice(QUOTED).replace('"', '""') + '"')
    line = "@ " + rng.choice(["=", "=", "+="]) + " " + rng.choice([", ", ",", " , "]).join(items)
    return line + (rng.choice(NOTES) if rng.random() < 0.35 else "")


def _long(rng):
    """A long file of one kind of line."""
    kind = rng.randrange(3)
    if kind == 0:
        lines = ["[tray]", "paper = v0,\\"] + [f"  v{i},\\" for i in range(1, 1200)] + ["  end", "size = 1", "bad"]
    elif kind == 1:
        lines = ["[tray]", 'paper = "' + '"", ' * 2500 + '", end', 'size = "' + "a # " * 1200 + '" b', "mode = 1"]
    else:
        lines = [f"k{rng.randrange(200)} {rng.choice(['=', '+='])} v{i}" if i % 40 else f"[s{rng.randrange(9)}]" for i in range(1200)]
    return "\n".join(lines)
