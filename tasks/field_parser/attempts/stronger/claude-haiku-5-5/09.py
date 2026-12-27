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
        i += 1
        if line.endswith('\\'):
            parts = [line[:-1]]
            while i < n:
                nxt = raw[i]
                i += 1
                stripped = nxt.lstrip(' ')
                if stripped.endswith('\\'):
                    parts.append(stripped[:-1])
                else:
                    parts.append(stripped)
                    break
            else:
                pass
            # If we ended with a continuation (last line ended with backslash
            # but was the last line of the file), the trailing backslash was
            # already removed from that last piece above only when it was
            # followed by more text; handle the final-line case below.
            result.append((start, ''.join(parts)))
        else:
            result.append((start, line))
    return result


def _strip_comment(line):
    """Remove comment; respects double-quoted regions."""
    out = []
    in_q = False
    i = 0
    n = len(line)
    while i < n:
        c = line[i]
        if c == '"':
            in_q = not in_q
            out.append(c)
        elif c == '#' and not in_q and (i == 0 or line[i - 1] == ' '):
            break
        else:
            out.append(c)
        i += 1
    return ''.join(out)


def _split_items(s):
    """Split value string into items per the quoting rules.

    Returns list of items, or None on syntax error.
    """
    items = []
    i = 0
    n = len(s)
    # Parse sequence of comma-separated segments respecting quotes.
    segments = []
    cur = []
    in_q = False
    j = 0
    while j < n:
        c = s[j]
        if c == '"':
            in_q = not in_q
            cur.append(c)
        elif c == ',' and not in_q:
            segments.append(''.join(cur))
            cur = []
        else:
            cur.append(c)
        j += 1
    if in_q:
        return None
    segments.append(''.join(cur))

    for seg in segments:
        t = seg.strip(' ')
        if t.startswith('"'):
            # must be a complete quoted item
            if len(t) < 2 or not t.endswith('"'):
                return None
            inner = t[1:-1]
            # inside: doubled quotes allowed, single not allowed
            k = 0
            buf = []
            m = len(inner)
            while k < m:
                if inner[k] == '"':
                    if k + 1 < m and inner[k + 1] == '"':
                        buf.append('"')
                        k += 2
                    else:
                        return None
                else:
                    buf.append(inner[k])
                    k += 1
            items.append(''.join(buf))
        else:
            if '"' in t:
                return None
            if t == '':
                continue
            items.append(t)
    return items


def solve(data):
    text = data.get('text', '')
    lines = _join_lines(text)

    sections = {}          # name -> dict(key -> items list), insertion-ordered
    section_order = []
    current = ''
    sections[current] = {}
    section_order.append(current)
    errors = []

    for lineno, raw_line in lines:
        content = _strip_comment(raw_line).strip(' ')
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
            current = name
            if current not in sections:
                sections[current] = {}
                section_order.append(current)
            continue

        # field
        eq = content.find('=')
        if eq == -1:
            errors.append(lineno)
            continue
        op_add = False
        key_part = content[:eq]
        if key_part.endswith('+'):
            op_add = True
            key_part = key_part[:-1]
        key = key_part.strip(' ')
        if not _NAME_RE.match(key):
            errors.append(lineno)
            continue
        value = content[eq + 1:]
        items = _split_items(value)
        if items is None:
            errors.append(lineno)
            continue
        key = key.lower()
        sec = sections[current]
        if op_add:
            if key in sec:
                sec[key].extend(items)
            else:
                sec[key] = list(items)
        else:
            if key in sec:
                del sec[key]
            if items:
                sec[key] = list(items)

    out_sections = []
    for name in section_order:
        fields = sections[name]
        if not fields:
            continue
        out_sections.append({
            'name': name,
            'fields': [{'key': k, 'items': list(v)} for k, v in fields.items()],
        })

    return {'sections': out_sections, 'errors': sorted(errors)}
