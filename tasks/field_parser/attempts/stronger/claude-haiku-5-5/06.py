import re

_NAME_RE = re.compile(r'^[A-Za-z0-9_.\-]+$')


def _join_lines(text):
    """Return list of (lineno, logical_line) after backslash continuation."""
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
            # backslash at end of last line of file: only removed
            line = line[:-1]
        result.append((start, line))
        i += 1
    return result


def _strip_comment(line):
    """Remove comment: '#' outside quotes that is first char or after a space."""
    in_q = False
    for idx, ch in enumerate(line):
        if ch == '"':
            in_q = not in_q
        elif ch == '#' and not in_q:
            if idx == 0 or line[idx - 1] == ' ':
                return line[:idx]
    return line


def _split_items(s):
    """Split value string by commas outside quotes. Returns (ok, items)."""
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
        return False, []
    parts.append(''.join(cur))

    items = []
    for p in parts:
        p = p.strip(' ')
        if p == '':
            continue
        if p.startswith('"'):
            # must be a single quoted item
            if len(p) < 2 or not p.endswith('"'):
                return False, []
            inner = p[1:-1]
            # validate: double quotes must be paired
            k = 0
            out = []
            ok = True
            while k < len(inner):
                if inner[k] == '"':
                    if k + 1 < len(inner) and inner[k + 1] == '"':
                        out.append('"')
                        k += 2
                    else:
                        ok = False
                        break
                else:
                    out.append(inner[k])
                    k += 1
            if not ok:
                return False, []
            items.append(''.join(out))
        else:
            if '"' in p:
                return False, []
            items.append(p)
    return True, items


def _quoted_empty_ok(s):
    return True


def _parse_items_raw(s):
    """Parse items keeping quoted empty strings; unquoted empties dropped."""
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
        return False, []
    parts.append(''.join(cur))

    items = []
    for p in parts:
        p = p.strip(' ')
        if p == '':
            continue
        if p.startswith('"'):
            if len(p) < 2 or not p.endswith('"'):
                return False, []
            inner = p[1:-1]
            k = 0
            out = []
            while k < len(inner):
                if inner[k] == '"':
                    if k + 1 < len(inner) and inner[k + 1] == '"':
                        out.append('"')
                        k += 2
                    else:
                        return False, []
                else:
                    out.append(inner[k])
                    k += 1
            items.append(''.join(out))
        else:
            if '"' in p:
                return False, []
            items.append(p)
    return True, items


def solve(data):
    text = data.get("text", "")
    lines = _join_lines(text)

    sections = {}      # name -> dict(key -> items list), insertion-ordered keys
    order = []         # section names in first-appearance order
    current = ""
    sections[""] = {}
    order.append("")
    errors = []

    for lineno, raw_line in lines:
        stripped = _strip_comment(raw_line).strip(' ')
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
            if name not in sections:
                sections[name] = {}
                order.append(name)
            current = name
            continue

        eq = stripped.find('=')
        if eq == -1:
            errors.append(lineno)
            continue
        op_add = False
        key_part = stripped[:eq]
        if key_part.endswith('+'):
            op_add = True
            key_part = key_part[:-1]
        key = key_part.strip(' ')
        if not _NAME_RE.match(key):
            errors.append(lineno)
            continue
        key = key.lower()
        value = stripped[eq + 1:]
        ok, items = _parse_items_raw(value)
        if not ok:
            errors.append(lineno)
            continue

        sec = sections[current]
        if op_add:
            if key in sec:
                if items:
                    sec[key] = sec[key] + items
            else:
                if items:
                    sec[key] = list(items)
        else:
            if key in sec:
                del sec[key]
            if items:
                sec[key] = list(items)

    out_sections = []
    for name in order:
        fields = sections[name]
        if not fields:
            continue
        out_sections.append({
            "name": name,
            "fields": [{"key": k, "items": list(v)} for k, v in fields.items()],
        })

    return {"sections": out_sections, "errors": sorted(set(errors))}
