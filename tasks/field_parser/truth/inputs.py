"""Truth inputs: short files made of awkward lines. No grader sees them."""

ITEMS = ["a", "b", "c d", "x#y", "#z", "\\", "a\\b", "=", "p=q", "+", "[n]", "A", '""', '" "', '"a,b"', '" a # b "', '"x""y"',
         '""""', '"#"', '"="', '"\\"', '", "']
BROKEN = ['"', '"a', 'a"', '"a"b', 'a "b"', '"a" "b"', '"""', '"a"b"', '"a"#c']
KEYS = ["k", "K", "key", "Key", "m.1", "m_2", "0", "-"]
NAMES = ["s", "S", "t", "t.1", "0", "-_"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    make = rng.choice([_mixed, _mixed, _mixed, _keys, _keys, _sections, _sections, _joined, _joined, _noise, _long])
    lines = make(rng)
    # No line may end in two backslashes.
    text = "\n".join(line + " " if line.endswith("\\\\") else line for line in "\n".join(lines).split("\n"))
    return {"text": text}


def _pad(rng):
    return rng.choice(["", "", " ", "  "])


def _value(rng, broken=0.04, most=4):
    items = []
    for _ in range(rng.choice([0, 1, 1, 2, 2, 3, most])):
        kind = rng.random()
        item = rng.choice(BROKEN) if kind < broken else "" if kind < broken + 0.12 else rng.choice(ITEMS)
        items.append(_pad(rng) + item + _pad(rng))
    return ",".join(items)


def _comment(rng, share=0.2):
    if rng.random() >= share:
        return ""
    return rng.choice([" #", " # ", "  #", "#", "# "]) + rng.choice(["", "c", 'a "b" c', "k = 1", 'it"s', "x, y"])


def _field(rng, keys=KEYS, **options):
    operator = rng.choice(["=", "=", "+=", "+="] + ["+ ="] * (rng.random() < 0.1))
    return _pad(rng) + rng.choice(keys) + _pad(rng) + operator + _value(rng, **options) + _comment(rng)


def _header(rng, names=NAMES):
    return f"{_pad(rng)}[{_pad(rng)}{rng.choice(names)}{_pad(rng)}]{_pad(rng)}{_comment(rng, 0.15)}"


def _bad(rng):
    return rng.choice(["k", "= a", "+= a", "[]", "[ ]", "[s", "[s t]", "[s] x", "[s]]", "[s]# c", "k y = a", "k! = a", '"k" = a',
                       "k#1 = a", 'k = "a', "k + = a", "k++= a", "[", "]", "=", "\\ = a", 'k = a, "b'])


def _line(rng):
    kind = rng.random()
    if kind < 0.6:
        return _field(rng)
    if kind < 0.78:
        return _header(rng)
    if kind < 0.88:
        return _bad(rng)
    return rng.choice(["", " ", "#", " # c", '# "', "#k = a", "k #= a", "k = # a", "k =# a"])


def _mixed(rng):
    """A bit of everything."""
    return [_line(rng) for _ in range(rng.randint(0, 12))]


def _keys(rng):
    """The same few keys set, added to and removed again and again."""
    keys = rng.sample(["k", "K", "m", "n"], 3)
    lines = [_field(rng, keys, broken=0.02, most=2) for _ in range(rng.randint(3, 10))]
    lines += [f"{rng.choice(keys)} {rng.choice(['=', '+='])}{rng.choice(['', ' ,', ' # a', ' a', ' b'])}" for _ in range(3)]
    rng.shuffle(lines)
    return lines


def _sections(rng):
    """Sections opened again, left empty, emptied later, or with a bad header."""
    lines = []
    for _ in range(rng.randint(2, 7)):
        lines.append(rng.choice(["[s", "[s t]", "[]", "[t] t"]) if rng.random() < 0.2 else _header(rng, ["s", "S", "t"]))
        lines += [rng.choice(["k = a", "k = b", "k =", "m += c", "K += d", "m ="]) for _ in range(rng.randint(0, 2))]
    return lines[rng.randint(0, 1):]


def _joined(rng):
    """Lines cut at any place by a backslash, comments too, and errors after them."""
    lines = []
    for _ in range(rng.randint(1, 6)):
        line = _line(rng)
        for _ in range(rng.choice([0, 1, 1, 2])):
            place = rng.randint(0, len(line))
            line = line[:place] + "\\\n" + _pad(rng) + line[place:]
        if rng.random() < 0.15:
            line += rng.choice(["\\", "\\ ", " \\"])
        lines.append(line)
        if rng.random() < 0.3:
            lines.append(_pad(rng) + "# c" + rng.choice(["", " "]) + "\\")
            lines.append(rng.choice(["k = a", "m += b", "[t]", "bad"]))
    return lines


def _noise(rng):
    """Random characters that mean something."""
    return ["".join(rng.choice('kK=+,"" # []\\ a') for _ in range(rng.randint(0, 9))) if rng.random() < 0.5 else
            "k = " + "".join(rng.choice('a," #\\') for _ in range(rng.randint(0, 8))) for _ in range(rng.randint(1, 8))]


def _long(rng):
    """Longer files, and now and then one near the size limit."""
    if rng.random() < 0.05:
        return ["k += " + "a," * 1000 + "\\"] * 9 if rng.random() < 0.5 else ["k = a", "k += b"] * 1300
    return [_line(rng) for _ in range(rng.randint(20, 60))]


# For the gaps of docs/truth-gaps.md. Nothing above uses what follows.

WITH_OPERATOR = ["a += b", "+= b", "a+=b", "+=", '"x += y"', '"+="', "a +=", "p+=q", "m += 1", '"m += a, b"', "k += c", "+=+=", "a = b += c"]
CLOSING = ['"', '"a', 'a"', '"a" b', 'a "b"', '"a"b"', '"""', '"a, b', '"x" "y"']  # what makes the line an error, as its last item


def _plus_in_value(rng):
    """Fields with `+=` inside the value: the first `=` ends the key, whatever comes later. Often the key has items already, so that
    it shows whether the line sets or adds."""
    lines = []
    for _ in range(rng.choice([1, 1, 2, 3, 8])):
        key = rng.choice(["k", "K", "m", "m.1"])
        if rng.random() < 0.6:
            lines.append(f"{key} {rng.choice(['=', '=', '+='])} {rng.choice(['old', 'a, b', '1'])}")
        items = [rng.choice(ITEMS) for _ in range(rng.choice([0, 0, 1, 2]))]
        items.insert(rng.randint(0, len(items)), rng.choice(WITH_OPERATOR))
        operator = rng.choice(["=", "=", "=", "+="])
        lines.append(f"{_pad(rng)}{key}{_pad(rng)}{operator}{_pad(rng)}{rng.choice([', ', ',']).join(items)}{_comment(rng, 0.1)}")
        lines += [_line(rng) for _ in range(rng.choice([0, 0, 1, 2]))]
    return {"text": _allowed("\n".join(lines))}


def _long_error(rng):
    """A line with 40 items or more, up to the size limit, and an error at its end. Some items are only spaces, so a pattern that
    allows spaces before and after an optional item can read the line in many ways, and tries them all before it gives up."""
    count = rng.choice([40, 60, 100, 300, 1000, 3000])
    items = rng.choice([[""], ["", "a"], ["", "a b", "word"], ["", '"a"', '"b, c"', '""'], ["", "a", '"b c"', "x y z"]])
    pad = rng.choice([" ", " ", "  "])
    count = min(count, 18_000 // max(len(pad + item + pad + ",") for item in items))
    blank = set(rng.sample(range(count), count // 3))
    value = ",".join(pad + ("" if n in blank else rng.choice(items)) + pad for n in range(count))
    line = f"{rng.choice(['k', 'Key', 'm.1'])} {rng.choice(['=', '+='])} "
    line += value + "," + pad + rng.choice(CLOSING)
    if rng.random() < 0.3:
        place = rng.randint(4, len(line) - 1)
        line = line[:place] + "\\\n" + line[place:]
    before, after = ([_line(rng) for _ in range(rng.randint(0, 4))] for _ in range(2))
    return {"text": _allowed("\n".join([*before, "k = first", line, "m = last", *after]))}


def _allowed(text):
    """The text with a space after every line that ends in two backslashes."""
    return "\n".join(line + " " if line.endswith("\\\\") else line for line in text.split("\n"))


GAPS = [("plus_in_value", 150, _plus_in_value), ("long_error", 20, _long_error)]
