import re

_NAME_RE = re.compile(r'^[A-Za-z0-9_.\-]+$')


def _join_lines(text):
    """Return list of (lineno, content) after backslash continuation."""
    raw = text.split('\n')
    result = []
    i = 0
    n = len(raw)
    while i < n:
        start = i + 1
        line = raw[i]
        if line.endswith('\\'):
            parts = [line[:-1]]
            i += 1
            while True:
                if i >= n:
                    break
                nxt = raw[i]
                if nxt.endswith('\\') and i < n - 1:
                    parts.append(nxt.lstrip(' ')[:-1] if False else nxt.lstrip(' ')[:-1])
                    i += 1
                    continue
                if nxt.endswith('\\') and i == n - 1:
                    parts.append(nxt.lstrip(' ')[:-1])
                    i += 1
                    break
                parts.append(nxt.lstrip(' '))
                i += 1
                break
            result.append((start, ''.join(parts)))
        else:
            result.append((start, line))
            i += 1
    return result


def _strip_comment(line):
    """Remove quoted-aware comments."""
    out = []
    in_q = False
    idx = 0
    L = len(line)
    while idx < L:
        c = line[idx]
        if c == '"':
            in_q = not in_q
            out.append(c)
        elif c == '#' and not in_q and (idx == 0 or line[idx - 1] == ' '):
            break
        else:
            out.append(c)
        idx += 1
    return ''.join(out)


def _split_items(s):
    """Split value string into items per the quoting rules. Returns None on error."""
    items = []
    i = 0
    L = len(s)
    # tokenise: each item is raw text segment separated by commas outside quotes
    segments = []
    cur = []
    in_q = False
    while i < L:
        c = s[i]
        if c == '"':
            in_q = not in_q
            cur.append(c)
        elif c == ',' and not in_q:
            segments.append(''.join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    if in_q:
        return None
    segments.append(''.join(cur))

    for seg in segments:
        t = seg.strip(' ')
        if t == '':
            continue
        if t.startswith('"'):
            # must be fully quoted
            if len(t) < 2 or not t.endswith('"'):
                return None
            inner = t[1:-1]
            # inner: doubled quotes only
            j = 0
            buf = []
            ok = True
            while j < len(inner):
                if inner[j] == '"':
                    if j + 1 < len(inner) and inner[j + 1] == '"':
                        buf.append('"')
                        j += 2
                    else:
                        ok = False
                        break
                else:
                    buf.append(inner[j])
                    j += 1
            if not ok:
                return None
            items.append(''.join(buf))
        else:
            if '"' in t:
                return None
            items.append(t)
    return items


def solve(data):
    text = data.get('text', '')
    lines = _join_lines(text)

    sections = {}      # name -> ordered dict key -> items list
    order = []         # section names in first-appearance order
    current = ''
    sections[current] = {}
    order.append(current)
    errors = []

    for lineno, raw in lines:
        content = _strip_comment(raw).strip(' ')
        if content == '':
            continue
        if content.startswith('['):
            if not content.endswith(']') or len(content) < 2:
                errors.append(lineno)
                continue
            name = content[1:-1].strip(' ')
            if not _NAME_RE.match(name):
                errors.append(lineno)
                continue
            if name not in sections:
                sections[name] = {}
                order.append(name)
            current = name
            continue

        # field
        eq = content.find('=')
        if eq == -1:
            errors.append(lineno)
            continue
        op_plus = eq > 0 and content[eq - 1] == '+'
        if op_plus:
            key_raw = content[:eq - 1]
        else:
            key_raw = content[:eq]
        key = key_raw.strip(' ')
        if not _NAME_RE.match(key):
            errors.append(lineno)
            continue
        key = key.lower()
        value = content[eq + 1:]
        items = _split_items(value)
        if items is None:
            errors.append(lineno)
            continue

        sec = sections[current]
        if op_plus:
            if key in sec:
                sec[key] = sec[key] + items
            else:
                if items:
                    sec[key] = list(items)
        else:
            if key in sec:
                del sec[key]
            if items:
                sec[key] = list(items)
            # if no items, key removed (already deleted)

    out_sections = []
    for name in order:
        fields = sections[name]
        if not fields:
            continue
        out_sections.append({
            'name': name,
            'fields': [{'key': k, 'items': list(v)} for k, v in fields.items()],
        })

    return {'sections': out_sections, 'errors': sorted(set(errors))}
