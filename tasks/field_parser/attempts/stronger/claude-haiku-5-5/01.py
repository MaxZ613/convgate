import re


_NAME_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")


def _join_lines(text):
    """Return list of (line_number, logical_line) after backslash continuation."""
    physical = text.split("\n")
    result = []
    i = 0
    n = len(physical)
    while i < n:
        start_no = i + 1
        line = physical[i]
        while line.endswith("\\"):
            if i + 1 >= n:
                # trailing backslash on last line: just remove it
                line = line[:-1]
                break
            i += 1
            nxt = physical[i].lstrip(" ")
            line = line[:-1] + nxt
        result.append((start_no, line))
        i += 1
    return result


def _strip_comment(line):
    in_quote = False
    for idx, ch in enumerate(line):
        if ch == '"':
            in_quote = not in_quote
        elif ch == "#" and not in_quote:
            if idx == 0 or line[idx - 1] == " ":
                return line[:idx]
    return line


def _parse_items(value):
    """Split value into items. Return list of strings, or None on error."""
    # First split on commas outside quotes.
    raw_parts = []
    cur = []
    in_quote = False
    for ch in value:
        if ch == '"':
            in_quote = not in_quote
            cur.append(ch)
        elif ch == "," and not in_quote:
            raw_parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    if in_quote:
        return None
    raw_parts.append("".join(cur))

    items = []
    for part in raw_parts:
        part = part.strip(" ")
        if part == "":
            continue
        if part.startswith('"'):
            # Must be a complete quoted item: "...." with doubled quotes inside.
            if len(part) < 2:
                return None
            body = part[1:]
            # parse body until a single closing quote at the end
            out = []
            j = 0
            closed = False
            while j < len(body):
                ch = body[j]
                if ch == '"':
                    if j + 1 < len(body) and body[j + 1] == '"':
                        out.append('"')
                        j += 2
                        continue
                    # closing quote; must be at end of body
                    if j == len(body) - 1:
                        closed = True
                        break
                    return None
                out.append(ch)
                j += 1
            if not closed:
                return None
            items.append("".join(out))
        else:
            if '"' in part:
                return None
            items.append(part)
    return items


def _parse_value_items(value):
    # Quoted empty item "" must be kept; unquoted empties dropped.
    return _parse_items(value)


def solve(data):
    text = data.get("text", "")
    lines = _join_lines(text)

    sections = {}  # name -> {"fields": dict(key -> list)}
    order = []     # section names in first-appearance order
    errors = []

    def ensure_section(name):
        if name not in sections:
            sections[name] = {}
            order.append(name)
        return sections[name]

    current = ""
    ensure_section(current)  # empty-name section first by default placeholder

    for lineno, raw in lines:
        stripped = _strip_comment(raw).strip(" ")
        if stripped == "":
            continue

        if stripped.startswith("["):
            if not stripped.endswith("]") or len(stripped) < 2:
                errors.append(lineno)
                continue
            name = stripped[1:-1].strip(" ")
            if not _NAME_RE.match(name):
                errors.append(lineno)
                continue
            ensure_section(name)
            current = name
            continue

        # field line
        eq = stripped.find("=")
        if eq == -1:
            errors.append(lineno)
            continue
        op_plus = eq > 0 and stripped[eq - 1] == "+"
        key_end = eq - 1 if op_plus else eq
        key = stripped[:key_end].strip(" ")
        if not _NAME_RE.match(key):
            errors.append(lineno)
            continue
        key = key.lower()
        value = stripped[eq + 1:]
        items = _parse_value_items(value)
        if items is None:
            errors.append(lineno)
            continue

        sec = sections[current]
        if op_plus:
            if key in sec:
                sec[key].extend(items)
            else:
                if items:
                    sec[key] = list(items)
        else:
            sec.pop(key, None)
            if items:
                sec[key] = list(items)

    out_sections = []
    for name in order:
        fields = sections[name]
        if not fields:
            continue
        out_sections.append({
            "name": name,
            "fields": [{"key": k, "items": v} for k, v in fields.items()],
        })

    return {"sections": out_sections, "errors": sorted(set(errors))}
