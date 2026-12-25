"""Inputs for field_parser, made to sit on the edges of the rules of spec.md."""

SECTIONS = ["tray", "Tray", "net", "a.b", "x-1", "Z_9", "0"]
KEYS = ["paper", "Paper", "PAPER", "ink", "Ink", "k-1", "k_1", "a.b", "7"]
BAD_HEADERS = ["[]", "[  ]", "[a b]", "[net", "[net] x", "[net]]", "[[net]]", "[a+b]", '["net"]', "[net,tray]", "[a#b]",
               "[", "[net]=1", "[net] = 1", "[net]#x", "[a=b]"]
BAD_FIELDS = ["paper", "= 1", "+= 1", "+=", "=", "my key = 1", 'ink = a"b', 'ink = a"b"', 'ink = "a" b', 'ink = "a', 'ink = "',
              'ink = "a"b"', 'ink = "a" "b"', 'ink = x, "a"b, y', '"ink" = 1', "ink + = 1", "ink++= 1", "in,k = 1", "ink] = 1",
              "paper : 1", 'paper = """', 'ink = """a"', 'ink = 1, a "b, c" d', "a#b = 1", "+ink = 1", 'ink = "a""', "]",
              'ink = "a, b', 'ink += "x" y', 'pa"p"er = 1', "ink - = 2"]


def item(rng, n):
    word = rng.choice(["a", "B", "red", "x"]) + str(n)
    return rng.choice([
        lambda: word, lambda: word, lambda: word + " " + rng.choice("cde"), lambda: word + "  z", lambda: word + "#h",
        lambda: "a=" + word, lambda: word + "+=1", lambda: "[" + word + "]", lambda: word + "\\n", lambda: word + "'s",
        lambda: f'"{word}"', lambda: f'"{word}, y"', lambda: f'" {word} "', lambda: f'"{word} # no"', lambda: f'"# {word}"',
        lambda: f'"{word} ""q"" z"', lambda: f'"""{word}"""', lambda: '""', lambda: '""""', lambda: '" "', lambda: "", lambda: " ",
        lambda: f'"{word}=1"', lambda: f'"[{word}]"', lambda: word.upper(),
    ])()


def field(rng, n):
    key = rng.choice(KEYS)
    operator = rng.choice(["=", "=", "+=", "+="])
    count = rng.choice([0, 1, 1, 1, 2, 2, 3])
    space = [rng.choice(["", " ", " ", "  "]) for _ in range(4)]
    items = [space[2] + item(rng, 10 * n + i) + rng.choice(["", "", " "]) for i in range(count)]
    return key + space[0] + operator + space[1] + ",".join(items) + (rng.choice([",", ", ", ",,"]) if rng.random() < 0.12 else "")


def comment(rng):
    return rng.choice(["# note", "#", "#x = 1", "# [net]", '# it"s', "# a, b", '# "q"', "## x"])


def cut(rng, line):
    """The line continued once or more, somewhere a backslash and spaces can be put without changing it."""
    for _ in range(rng.choice([1, 1, 2])):
        places = [i for i in range(len(line)) if line[i] not in " \\\n" and (i == 0 or line[i - 1] not in "\\\n")]
        if not places:
            break
        i = rng.choice(places)
        line = line[:i] + "\\\n" + " " * rng.choice([0, 1, 2, 4]) + line[i:]
    return line


def generate(rng):
    lines = []
    sections = rng.sample(SECTIONS, rng.randint(2, 4))
    if rng.random() < 0.6:
        # headers alone, so that the order of names and of first keys can differ
        lines += [f"[{name}]" for name in rng.sample(sections, rng.randint(1, len(sections)))]
        if rng.random() < 0.5:
            lines.insert(0, field(rng, 99))
    for n in range(rng.randint(14, 26)):
        kind = rng.random()
        if kind < 0.17:
            space = rng.choice(["", " "])
            line = f"[{space}{rng.choice(sections)}{space}]"
        elif kind < 0.23:
            line = rng.choice(BAD_HEADERS)
        elif kind < 0.34:
            line = rng.choice(BAD_FIELDS)
        elif kind < 0.39:
            line = rng.choice(["", "  ", comment(rng)])
        else:
            line = field(rng, n)
        if rng.random() < 0.12:
            line += rng.choice([" ", " ", "  ", ""]) + comment(rng)
        if rng.random() < 0.12:
            line = " " * rng.randint(1, 3) + line
        if rng.random() < 0.1:
            line += " " * rng.randint(1, 2)
        if rng.random() < 0.16:
            line = cut(rng, line)
            if rng.random() < 0.3:  # continued by what looks like a line of its own
                tail = rng.choice([comment(rng), "  " + comment(rng), " , more", "[net]", "", "  "])
                line += rng.choice(["", " "]) + "\\\n" + tail
        lines.append(line)
    if rng.random() < 0.12:
        lines[-1] = lines[-1] + "\\"
    elif rng.random() < 0.6:
        lines.append("")
    text = "\n".join(lines)
    while "\\\\\n" in text or text.endswith("\\\\"):
        text = text.replace("\\\\\n", "\\\n")
        text = text[:-1] if text.endswith("\\\\") else text
    return {"text": text}
