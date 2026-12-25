"""Wrong: comments are removed before lines are joined, so a comment that ends in a backslash doesn't take in the next line."""


def is_name(text):
    return bool(text) and all(c.isalnum() or c in "-_." for c in text)


def join_lines(text):
    lines = [cut(line)[0] for line in text.split("\n")]
    i = 0
    while i < len(lines):
        first, line = i + 1, lines[i]
        while lines[i].endswith("\\"):
            line = line[:-1]
            i += 1
            if i == len(lines):
                break
            line += lines[i].lstrip(" ")
        i += 1
        yield first, line


def cut(line):
    """The line without its comment, and the places of the commas outside quotes."""
    commas, i = [], 0
    while i < len(line):
        c = line[i]
        if c == '"':
            end = line.find('"', i + 1)
            if end < 0:
                break  # the lonely quote makes this line an error whatever follows
            i = end
        elif c == ",":
            commas.append(i)
        elif c == "#" and (i == 0 or line[i - 1] == " "):
            return line[:i], commas
        i += 1
    return line, commas


def read_item(item):
    """The text of an item, or None if its quotes are wrong."""
    if item[0] != '"':
        return None if '"' in item else item
    if len(item) == 1 or item[-1] != '"':
        return None
    pieces = item[1:-1].split('""')
    return None if any('"' in piece for piece in pieces) else '"'.join(pieces)


def solve(data):
    order, content, errors = [""], {"": []}, []  # content: {section: [[key, items], ...]}
    section = ""
    for number, raw in join_lines(data["text"]):
        line, commas = cut(raw)
        body = line.strip(" ")
        if body == "":
            continue
        if body[0] == "[":
            name = body[1:-1].strip(" ")
            if body[-1] != "]" or not is_name(name):
                errors.append(number)
                continue
            section = name
            if name not in content:
                order.append(name)
                content[name] = []
            continue

        equals = line.find("=")
        adding = equals > 0 and line[equals - 1] == "+"
        key = line[: equals - adding].strip(" ").lower()
        ends = [c for c in commas if c > equals] + [len(line)]
        pieces = [line[a + 1: b].strip(" ") for a, b in zip([equals] + ends, ends)]
        items = [read_item(piece) for piece in pieces if piece]
        if equals < 0 or not is_name(key) or None in items:
            errors.append(number)
            continue

        fields = content[section]
        old = next((field for field in fields if field[0] == key), None)
        if adding and old:
            old[1] += items
            continue
        if old:
            fields.remove(old)
        if items:
            fields.append([key, items])

    return {
        "sections": [{"name": name, "fields": [{"key": k, "items": items} for k, items in content[name]]}
                     for name in order if content[name]],
        "errors": errors,
    }
