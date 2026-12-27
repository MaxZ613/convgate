import re

_NAME_RE = re.compile(r'^[A-Za-z0-9_.\-]+$')


def _join_lines(text):
    """Return list of (line_number, logical_line) after continuation joining."""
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
            while i < n:
                nxt = raw[i]
                if nxt.endswith('\\'):
                    parts.append(nxt[:-1].lstrip(' '))
                    i += 1
                    continue
                else:
                    parts.append(nxt.lstrip(' '))
                    i += 1
                    break
            else:
                # ran out of lines; last part was already appended as continuation
                pass
            result.append((start, ''.join(parts)))
        else:
            result.append((start, line))
            i += 1
    return result


def _strip_comment(line):
    """Remove comments outside quotes. Returns the content before comment."""
    in_q = False
    i = 0
    n = len(line)
    while i < n:
        c = line[i]
        if c == '"':
            in_q = not in_q
        elif c == '#' and not in_q:
            if i == 0 or line[i - 1] == ' ':
                return line[:i]
        i += 1
    return line


def _split_items(s):
    """Split value string into items per the quoting rules. Returns list or None on error."""
    items = []
    i = 0
    n = len(s)
    # parse items separated by commas, respecting quotes
    while True:
        # collect raw item text up to an unquoted comma
        j = i
        in_q = False
        while j < n:
            c = s[j]
            if c == '"':
                in_q = not in_q
            elif c == ',' and not in_q:
                break
            j += 1
        if in_q:
            return None
        raw = s[i:j].strip(' ')
        items.append(raw)
        if j >= n:
            break
        i = j + 1
    result = []
    for raw in items:
        if raw.startswith('"'):
            # must be a complete quoted string
            if len(raw) < 2 or not raw.endswith('"'):
                return None
            inner = raw[1:-1]
            # inside: doubled quotes allowed, single not allowed
            k = 0
            out = []
            m = len(inner)
            while k < m:
                c = inner[k]
                if c == '"':
                    if k + 1 < m and inner[k + 1] == '"':
                        out.append('"')
                        k += 2
                        continue
                    return None
                out.append(c)
                k += 1
            result.append(''.join(out))
        else:
            if '"' in raw:
                return None
            if raw == '':
                continue
            result.append(raw)
    return result


def solve(data):
    text = data.get('text', '')
    lines = _join_lines(text)

    sections = {}      # name -> dict(key -> list) preserving insertion order
    section_order = []  # names in first-appearance order
    errors = []

    def ensure_section(name):
        if name not in sections:
            sections[name] = {}
            section_order.append(name)

    current = ''
    ensure_section(current)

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
            ensure_section(current)
            continue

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
            # if no items, key removed (already deleted above)

    out_sections = []
    for name in section_order:
        fields = sections[name]
        if not fields:
            continue
        out_sections.append({
            'name': name,
            'fields': [{'key': k, 'items': list(v)} for k, v in fields.items()],
        })

    return {'sections': out_sections, 'errors': sorted(set(errors))}
