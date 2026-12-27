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
        i += 1
        while line.endswith('\\') and i < n:
            # remove trailing backslash, then strip leading spaces of next line
            line = line[:-1] + raw[i].lstrip(' ')
            i += 1
        if line.endswith('\\') and i == n:
            # backslash at end of the last line of file: removed
            line = line[:-1]
        result.append((start, line))
    return result


def _strip_comment(line):
    """Remove comment outside quotes. '#' starts comment at line start or after space."""
    in_q = False
    out = []
    for idx, ch in enumerate(line):
        if ch == '"':
            in_q = not in_q
            out.append(ch)
            continue
        if not in_q and ch == '#':
            if idx == 0 or line[idx - 1] == ' ':
                break
        out.append(ch)
    return ''.join(out)


def _split_items(s):
    """Split value into items. Returns list of items or None on error."""
    # tokenize respecting quotes
    raw_items = []
    cur = []
    in_q = False
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == '"':
            in_q = not in_q
            cur.append(ch)
        elif ch == ',' and not in_q:
            raw_items.append(''.join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    if in_q:
        return None
    raw_items.append(''.join(cur))

    items = []
    for r in raw_items:
        t = r.strip(' ')
        if t == '':
            continue
        if t.startswith('"'):
            # must be a quoted string ending with a quote, with doubled quotes inside
            if len(t) < 2 or not t.endswith('"'):
                return None
            body = t[1:-1]
            # validate: quotes inside must appear in pairs
            j = 0
            res = []
            m = len(body)
            while j < m:
                if body[j] == '"':
                    if j + 1 < m and body[j + 1] == '"':
                        res.append('"')
                        j += 2
                    else:
                        return None
                else:
                    res.append(body[j])
                    j += 1
            items.append(''.join(res))
        else:
            if '"' in t:
                return None
            items.append(t)
    return items


def _has_unpaired_quote_check(s):
    return s.count('"') % 2 == 0


def solve(data):
    text = data.get('text', '')
    sections = {}          # name -> dict{key: list}, insertion-ordered
    section_order = []     # names in first-appearance order
    errors = []

    current = ''
    sections[current] = {}
    section_order.append(current)
    # keys ordering per section: dict preserves insertion; "=" moves key to end
    # and removal deletes it.

    for lineno, line in _join_lines(text):
        stripped_full = line.strip(' ')
        if stripped_full.startswith('['):
            if not line.rstrip(' ').endswith(']') or len(line.strip(' ')) < 2:
                errors.append(lineno)
                continue
            name = line.strip(' ')[1:-1].strip(' ')
            # the header content between brackets, without spaces at ends
            inner = line.strip(' ')[1:-1]
            name = inner.strip(' ')
            if not _NAME_RE.match(name):
                errors.append(lineno)
                continue
            if name not in sections:
                sections[name] = {}
                section_order.append(name)
            current = name
            continue

        content = _strip_comment(line).strip(' ')
        if content == '':
            continue

        # field: find first '=' ; quotes in key part are not special per spec
        eq = content.find('=')
        if eq == -1:
            errors.append(lineno)
            continue
        op_plus = eq > 0 and content[eq - 1] == '+'
        if op_plus:
            key_raw = content[:eq - 1]
            op = '+='
        else:
            key_raw = content[:eq]
            op = '='
        key = key_raw.strip(' ')
        if not _NAME_RE.match(key):
            errors.append(lineno)
            continue
        key = key.lower()

        value = content[eq + 1:]
        if not _has_unpaired_quote_check(value):
            errors.append(lineno)
            continue
        items = _split_items(value)
        if items is None:
            errors.append(lineno)
            continue

        sec = sections[current]
        if op == '=':
            if key in sec:
                del sec[key]
            if items:
                sec[key] = list(items)
        else:
            if items:
                if key in sec:
                    sec[key] = sec[key] + items
                else:
                    sec[key] = list(items)

    out_sections = []
    for name in section_order:
        fields = sections[name]
        if not fields:
            continue
        out_sections.append({
            'name': name,
            'fields': [{'key': k, 'items': v} for k, v in fields.items()],
        })

    return {'sections': out_sections, 'errors': sorted(errors)}
