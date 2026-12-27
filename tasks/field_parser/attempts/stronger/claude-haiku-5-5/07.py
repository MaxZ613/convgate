import re

_NAME_RE = re.compile(r'^[A-Za-z0-9_.\-]+$')


def _join_lines(text):
    """Return list of (lineno, logical_line) after backslash continuation."""
    raw = text.split('\n')
    out = []
    i = 0
    n = len(raw)
    while i < n:
        start = i + 1
        line = raw[i]
        i += 1
        while line.endswith('\\'):
            if i < n:
                nxt = raw[i]
                i += 1
                line = line[:-1] + nxt.lstrip(' ')
            else:
                line = line[:-1]
                break
        out.append((start, line))
    return out


def _strip_comment(line):
    """Remove comment: '#' outside quotes that is at line start or after a space."""
    in_q = False
    for idx, ch in enumerate(line):
        if ch == '"':
            in_q = not in_q
        elif ch == '#' and not in_q:
            if idx == 0 or line[idx - 1] == ' ':
                return line[:idx]
    return line


def _split_items(s):
    """Split on commas outside quotes. Returns (ok, list_of_items_raw)."""
    parts = []
    cur = []
    in_q = False
    for ch in s:
        if ch == '"':
            in_q = not in_q
            cur.append(ch)
        elif ch == ',' and not in_q:
            parts.append(''.join(cur))
            cur = []
        else:
            cur.append(ch)
    if in_q:
        return False, None
    parts.append(''.join(cur))
    return True, parts


def _parse_item(raw):
    """Parse a single item. Returns (ok, value or None if omitted)."""
    t = raw.strip(' ')
    if t.startswith('"'):
        # must be a quoted item: "...."
        # scan
        i = 1
        buf = []
        n = len(t)
        while True:
            if i >= n:
                return False, None
            ch = t[i]
            if ch == '"':
                if i + 1 < n and t[i + 1] == '"':
                    buf.append('"')
                    i += 2
                    continue
                # closing quote
                if i != n - 1:
                    return False, None
                return True, ''.join(buf)
            buf.append(ch)
            i += 1
    else:
        if '"' in t:
            return False, None
        if t == '':
            return True, None
        return True, t


def _parse_items(s):
    ok, parts = _split_items(s)
    if not ok:
        return None
    items = []
    for p in parts:
        ok2, val = _parse_item(p)
        if not ok2:
            return None
        if val is not None:
            items.append(val)
    return items


def solve(data):
    text = data.get("text", "")
    lines = _join_lines(text)

    sections = {}          # name -> {"fields": dict key->list, "order": list}
    section_order = []     # names in first-appearance order
    errors = []

    def ensure_section(name):
        if name not in sections:
            sections[name] = {"keys": {}, "order": []}
            section_order.append(name)
        return sections[name]

    current = ""
    ensure_section(current)  # the empty-named section comes first

    for lineno, raw in lines:
        stripped = _strip_comment(raw).strip(' ')
        if stripped == '':
            continue

        if stripped.startswith('['):
            if not stripped.endswith(']') or len(stripped) < 2:
                errors.append(lineno)
                continue
            name = stripped[1:-1].strip(' ')
            if not _NAME_RE.match(name):
                errors.append(lineno)
                continue
            current = name
            ensure_section(current)
            continue

        eq = stripped.find('=')
        if eq == -1:
            errors.append(lineno)
            continue
        append = False
        keypart = stripped[:eq]
        if keypart.endswith('+'):
            append = True
            keypart = keypart[:-1]
        key = keypart.strip(' ')
        if not _NAME_RE.match(key):
            errors.append(lineno)
            continue
        key = key.lower()
        valpart = stripped[eq + 1:]
        items = _parse_items(valpart)
        if items is None:
            errors.append(lineno)
            continue

        sec = sections[current]
        if append:
            if key in sec["keys"]:
                if items:
                    sec["keys"][key].extend(items)
            else:
                if items:
                    sec["keys"][key] = list(items)
                    sec["order"].append(key)
        else:
            if items:
                if key in sec["keys"]:
                    del sec["keys"][key]
                    sec["order"].remove(key)
                sec["keys"][key] = list(items)
                sec["order"].append(key)
            else:
                if key in sec["keys"]:
                    del sec["keys"][key]
                    sec["order"].remove(key)

    out_sections = []
    for name in section_order:
        sec = sections[name]
        if not sec["order"]:
            continue
        fields = [{"key": k, "items": sec["keys"][k]} for k in sec["order"]]
        out_sections.append({"name": name, "fields": fields})

    return {"sections": out_sections, "errors": sorted(errors)}
