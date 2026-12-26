"""Small field files, dense in the places where the rules of the spec meet."""

SECTIONS = ["tray", "Tray", "net.lan", "scan-1", "a_b", "9", "Zed", "alpha"]
KEYS = ["paper", "size", "label", "x-1", "u_n", "v.2", "7"]
ITEMS = ["a4", "A4", "letter", "dark  blue", "a#b", "#fff", "C:\\tmp", "p=q", "[z]", "x += y", "b\\ ", "it's", "10", "a4",
         '"x, y"', '""', '""""', '"say ""hi"""', '" pad "', '"c # d"', '"b\\"', '"#"', '"a"",""b"', '"[t]"', '","', '"k = v"',
         '"  "', '"a4"']
BAD_ITEMS = ['a"b', '"a', '"a"b', '"a" "b"', 'a "b"', '"a""', '"', '"a"b"', '"a, b" c', 'a"', '"a"#b', 'a""', '"""', 'x "p, q"']
COMMENTS = ["# note", "#", "# a, b = c", '# it"s', '# "q"', "# [tray]", "#x # y", "# \"a, #b"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    names, keys = rng.sample(SECTIONS, 3), rng.sample(KEYS, 3)
    if rng.random() < 0.6:
        names[1] = names[0].swapcase()
    size = rng.randint(40, 80) if rng.random() < 0.04 else rng.randint(9, 20)
    lines = [_field(rng, keys) for _ in range(rng.choice([0, 1, 2]))]
    if rng.random() < 0.6:
        lines += [_header(rng, name) for name in rng.sample(names, 2)]
    while len(lines) < size:
        lines += _some(rng, names, keys)
    lines = [part for line in lines for part in _fold(rng, line)]
    if rng.random() < 0.3 and not lines[-1].endswith("\\"):
        lines[-1] += "\\"
    elif rng.random() < 0.4:
        lines.append("")
    return {"text": "\n".join(lines)}


def _some(rng, names, keys):
    kind = rng.random()
    if kind < 0.19:
        return [_header(rng, rng.choice(names))]
    if kind < 0.27:
        return [_bad_header(rng, rng.choice(names))]
    if kind < 0.35:
        return [_bad_field(rng, rng.choice(keys))]
    if kind < 0.42:
        return [_field(rng, keys, BAD_ITEMS)]
    if kind < 0.50:
        return [rng.choice(["", "   ", *COMMENTS, "  # in", "# more \\\n  " + rng.choice(keys) + " = hidden"])]
    if kind < 0.60:
        return [_key(rng, rng.choice(keys)) + rng.choice([" =", " +=", "=", "+=", " = ,", " += , ,", " = # none", " += # none"])]
    if kind < 0.66:
        key = rng.choice(keys)
        return [f"{key} =", f"{key} += {rng.choice(ITEMS)}"]
    return [_field(rng, keys)]


def _pad(rng):
    return " " * rng.choice([0, 0, 1, 1, 2])


def _key(rng, key):
    return rng.choice(["", "", "", "  "]) + rng.choice([key, key, key.upper(), key.capitalize()])


def _tail(rng):
    return rng.choice(["", "", "", " ", "  "]) if rng.random() < 0.75 else " " + rng.choice(COMMENTS)


def _header(rng, name):
    return rng.choice(["", "", "", " "]) + f"[{_pad(rng)}{name}{_pad(rng)}]" + _tail(rng)


def _bad_header(rng, name):
    return rng.choice([f"[{name}", "[]", "[ ]", f"[{name} x]", f"[{name}] x", f"[{name}/2]", f'["{name}"]', f"[[{name}]]",
                       f"[{name}] = a", f"[{name} # ]", f"[{name}]#", f"[{name}+]", f"[{name}],"])


def _bad_field(rng, key):
    return rng.choice([key, f"{key} a4", "= a4", "+= a4", f"{key} two = a4", f"{key} + = a4", f"{key} ++= a4", f'"{key}" = a4',
                       f"{key}: a4", f"{key}! = a4", f"{key} # = a4", f"{key}, b = a4", f"{key}] = a4", f"{key}# = a4", "=",
                       f"x[{key}]", f"{key}/ ="])


def _field(rng, keys, extra=()):
    """A field; with `extra`, one of its items comes from there."""
    items = [rng.choice(ITEMS) for _ in range(rng.choice([1, 1, 2, 3, 4]))]
    if extra:
        items[rng.randrange(len(items))] = rng.choice(extra)
    if rng.random() < 0.25:
        items.insert(rng.randint(0, len(items)), "")
    value = ",".join(_pad(rng) + item + _pad(rng) for item in items)
    return _key(rng, rng.choice(keys)) + _pad(rng) + rng.choice(["=", "=", "+="]) + value + _tail(rng)


def _fold(rng, line):
    """The line, now and then cut into continued ones."""
    if "\n" in line:
        return line.split("\n")
    parts = []
    while line and rng.random() < 0.25:
        at = rng.randrange(len(line) + 1)
        if line[:at].endswith("\\"):
            break
        parts.append(line[:at] + "\\")
        line = " " * rng.choice([0, 1, 3]) + line[at:]
    return [*parts, line + " " if line.endswith("\\") else line]
