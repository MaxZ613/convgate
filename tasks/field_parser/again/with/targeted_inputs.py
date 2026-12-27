"""Small settings files that use most rules of the spec at once."""

NAMES = ["tray", "Tray", "mail", "scan-1", "net.lan", "a_b", "7"]
KEYS = ["paper", "size", "label", "user_name", "x-1", "v.2"]
WORDS = ["a4", "Letter", "dark  blue", "10", "C:\\tmp", "c#4", "#ffcc00", "k=v", "[tray]", "a\\", "it's", "=", "+", "x-large"]
QUOTED = ["", " ", " lead", "trail ", "a, b", '"', 'say "hi"', '""', "x # y", "#", "a # b, c", '", "', "a\\", "k = v", "[mail]"]
NOTES = ["# note", "#", "#off = 1", "# [mail]", '# "', '# say "no', "# old \\\n  size = 1", "# a, b"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    names, keys = rng.sample(NAMES, rng.randint(2, 4)), rng.sample(KEYS, rng.randint(2, 4))
    if rng.random() < 0.3:
        names[:2] = ["tray", "Tray"]
    lines = []
    if rng.random() < 0.5:
        lines += [_line(rng, keys, names) for _ in range(rng.randint(1, 3))]
    if rng.random() < 0.6:
        lines += [_header(rng, name) for name in rng.sample(names, rng.randint(1, len(names)))]
    for _ in range(rng.choice([1, 2, 3, 3, 4, 4, 5, 12])):
        lines.append(_header(rng, rng.choice(names)))
        lines += [_line(rng, keys, names) for _ in range(rng.randint(0, 6))]
    text = "\n".join(_broken(rng, line) for line in lines)
    if rng.random() < 0.15 and not text.endswith("\\"):
        return {"text": text + "\\"}
    return {"text": text + rng.choice(["", "\n"])}


def _spaces(rng):
    return " " * rng.choice([0, 1, 1, 1, 2])


def _header(rng, name):
    line = f"[{name}]" if rng.random() < 0.7 else f"{_spaces(rng)}[{_spaces(rng)}{name}{_spaces(rng)}]"
    return line + (" " + rng.choice(NOTES) if rng.random() < 0.15 else "")


def _line(rng, keys, names):
    kind = rng.random()
    if kind < 0.05:
        return _spaces(rng)
    if kind < 0.12:
        return _spaces(rng) + rng.choice(NOTES)
    key = rng.choice(keys)
    if kind < 0.28:
        return _bad(rng, key, rng.choice(names))
    key = rng.choice([key, key, key.upper(), key.capitalize()])
    operator = rng.choice(["=", "=", "+="])
    value = _value(rng, rng.choice([0, 1, 1, 2, 2, 3]))
    line = (_spaces(rng) if rng.random() < 0.3 else "") + key + _spaces(rng) + operator + value
    if rng.random() < 0.25:
        line += " " + _spaces(rng) + rng.choice(NOTES)
    return line + " " if line.endswith("\\") else line


def _value(rng, count):
    value = _spaces(rng)
    for i in range(count):
        if i:
            value += rng.choice([",", ", ", ", ", " , ", ",,", ", , "])
        if rng.random() < 0.45:
            value += '"' + rng.choice(QUOTED + WORDS).replace('"', '""') + '"'
        else:
            word = rng.choice(WORDS)
            value = value.rstrip(" ") + word if word[0] == "#" and rng.random() < 0.8 else value + word
    return value + rng.choice(["", "", "", ",", " ,"])


def _bad(rng, key, name):
    if rng.random() < 0.4:
        return rng.choice([f"[{name}", f"[{name}] x", f"[{name} b]", "[]", f"[{name}]]", f"[{name}]#x", f"[{name}/b]", f"[{name}] = a", "[ ]",
                           f'["{name}"]'])
    if rng.random() < 0.35:
        return rng.choice([f"{key} 14", "= a", "+= a", f"{key} b = a", f"{key} + = a", f"{key}++=a", f'"{key}" = a', f"{key} # = a", key,
                           f"{key}/b = a"])
    return f"{key} {rng.choice(['=', '+='])} " + rng.choice([
        '"a', 'a "b"', '"a" b', '"a"b"', 'a, "b" "c"', '"a"#b', '"""', '"a\\""', 'b""', 'c, d"e, f"', 'a, "b # c', 'a"', '"a"x, c'])


def _broken(rng, line):
    """The line, now and then broken by a backslash. Mostly the next line starts with spaces."""
    if "\n" in line:
        return line
    for _ in range(rng.choice([0, 0, 0, 0, 1, 1, 2])):
        start = line.rfind("\n") + 1
        places = [p for p in range(start, len(line) + 1) if line[p - 1:p] != "\\"]
        if places:
            p = rng.choice(places)
            line = line[:p] + "\\\n" + " " * rng.choice([0, 1, 2, 4]) + line[p:]
    return line
