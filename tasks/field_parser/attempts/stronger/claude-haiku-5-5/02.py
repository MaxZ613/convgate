import re

_NAME_RE = re.compile(r'^[A-Za-z0-9_.\-]+$')


def _join_lines(text):
    """Return list of (line_number, joined_text) after backslash continuation."""
    raw = text.split('\n')
    result = []
    i = 0
    n = len(raw)
    while i < n:
        start = i + 1
        line = raw[i]
        while line.endswith('\\') and i + 1 < n:
            line = line[:-1]
            i += 1
            line = line + raw[i].lstrip(' ')
        if line.endswith('\\') and i + 1 >= n:
            # backslash at end of last line of file: just removed
            line = line[:-1]
        result.append((start, line))
        i += 1
    return result


def _strip_comment(line):
    """Remove comment: '#' outside quotes that is at line start or after a space."""
    in_quote = False
    for idx, ch in enumerate(line):
        if ch == '"':
            in_quote = not in_quote
        elif ch == '#' and not in_quote:
            if idx == 0 or line[idx - 1] == ' ':
                return line[:idx]
    return line


def _split_items(s):
    """Split value string on commas outside quotes. Returns (ok, items)."""
    # Tokenize into raw segments respecting quotes
    segments = []
    cur = []
    in_quote = False
    for ch in s:
        if ch == '"':
            in_quote = not in_quote
            cur.append(ch)
        elif ch == ',' and not in_quote:
            segments.append(''.join(cur))
            cur = []
        else:
            cur.append(ch)
    if in_quote:
        return False, []
    segments.append(''.join(cur))

    items = []
    for seg in segments:
        t = seg.strip(' ')
        if t == '':
            continue
        if t.startswith('"'):
            # must be a quoted item: "...." with doubled quotes inside
            # find closing quote
            j = 1
            buf = []
            closed = False
            L = len(t)
            while j < L:
                c = t[j]
                if c == '"':
                    if j + 1 < L and t[j + 1] == '"':
                        buf.append('"')
                        j += 2
                        continue
                    closed = True
                    j += 1
                    break
                buf.append(c)
                j += 1
            if not closed:
                return False, []
            if t[j:] != '':
                return False, []
            items.append(''.join(buf))
        else:
            if '"' in t:
                return False, []
            items.append(t)
    return True, items


def _parse_field(line):
    """Return (key, op, items) or None if invalid."""
    eq = line.find('=')
    if eq == -1:
        return None
    before = line[:eq]
    op = '='
    if before.endswith('+'):
        op = '+='
        before = before[:-1]
    key = before.strip(' ')
    if not _NAME_RE.match(key):
        return None
    value = line[eq + 1:]
    # Note: '=' inside value is ordinary; but quoted '=' within key part not possible
    ok, items = _split_items(value)
    if not ok:
        return None
    return key.lower(), op, items


def solve(data):
    text = data.get("text", "")
    lines = _join_lines(text)

    sections = {}   # name -> dict key -> items list (ordered by insertion)
    order = []      # section names in first-appearance order
    current = ""
    sections[""] = {}
    order.append("")
    errors = []

    for lineno, raw in lines:
        stripped = _strip_comment(raw).strip(' ')
        if stripped == '':
            continue
        if stripped.startswith('['):
            if not stripped.endswith(']'):
                errors.append(lineno)
                continue
            name = stripped[1:-1].strip(' ')
            if not _NAME_RE.match(name):
                errors.append(lineno)
                continue
            if name not in sections:
                sections[name] = {}
                order.append(name)
            current = name
            continue
        parsed = _parse_field(stripped)
        if parsed is None:
            errors.append(lineno)
            continue
        key, op, items = parsed
        sec = sections[current]
        if op == '=':
            sec.pop(key, None)
            if items:
                sec[key] = list(items)
        else:
            if key in sec:
                if items:
                    sec[key].extend(items)
            else:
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

    return {"sections": out_sections, "errors": sorted(errors)}
