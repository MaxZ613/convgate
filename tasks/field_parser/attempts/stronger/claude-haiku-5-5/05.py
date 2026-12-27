import re

_NAME_RE = re.compile(r'^[A-Za-z0-9_.\-]+$')


def _join_lines(text):
    """Return list of (line_number, joined_text) following continuation rules."""
    raw = text.split('\n')
    result = []
    i = 0
    n = len(raw)
    while i < n:
        start = i + 1
        line = raw[i]
        i += 1
        while line.endswith('\\') and i < n:
            # remove trailing backslash, then leading spaces of next line
            line = line[:-1] + raw[i].lstrip(' ')
            i += 1
        if line.endswith('\\') and i >= n:
            # backslash at end of last line of file: only removed
            # (this branch is reached only when the loop ended due to EOF)
            pass
        result.append((start, line))
    # Handle the case where the final joined line ended with a backslash
    # at EOF: it must be removed. The loop above only joins when there is
    # a next line, so strip a trailing backslash on the last physical line.
    if result:
        ln, last = result[-1]
        # Determine whether the last joined line came from a continuation
        # that reached EOF with a trailing backslash.
        if last.endswith('\\'):
            result[-1] = (ln, last[:-1])
    return result


def _strip_comment(line):
    """Remove comment outside quotes. Returns the line with comment removed."""
    in_quote = False
    out = []
    j = 0
    L = len(line)
    while j < L:
        c = line[j]
        if in_quote:
            out.append(c)
            if c == '"':
                in_quote = False
            j += 1
            continue
        if c == '"':
            in_quote = True
            out.append(c)
        elif c == '#' and (j == 0 or line[j - 1] == ' '):
            break
        else:
            out.append(c)
        j += 1
    return ''.join(out)


def _split_items(s):
    """Split value string into items per the quoting rules.

    Returns list of items, or None if a syntax error occurs.
    """
    items = []
    i = 0
    L = len(s)
    # Each item is parsed; commas separate items.
    # Parse segments.
    pos = 0
    while True:
        # skip leading spaces
        while pos < L and s[pos] == ' ':
            pos += 1
        if pos < L and s[pos] == '"':
            # quoted item
            pos += 1
            buf = []
            closed = False
            while pos < L:
                c = s[pos]
                if c == '"':
                    if pos + 1 < L and s[pos + 1] == '"':
                        buf.append('"')
                        pos += 2
                        continue
                    closed = True
                    pos += 1
                    break
                buf.append(c)
                pos += 1
            if not closed:
                return None
            item_val = ''.join(buf)
            # after closing quote: skip spaces, expect comma or end
            while pos < L and s[pos] == ' ':
                pos += 1
            if pos < L and s[pos] != ',':
                return None
            items.append(('q', item_val))
        else:
            # unquoted item up to next comma
            start = pos
            while pos < L and s[pos] != ',':
                if s[pos] == '"':
                    return None
                pos += 1
            raw_item = s[start:pos].strip(' ')
            if raw_item != '':
                items.append(('u', raw_item))
        if pos >= L:
            break
        # s[pos] == ','
        pos += 1
    return items


def _parse_value(s):
    parsed = _split_items(s)
    if parsed is None:
        return None
    out = []
    for kind, v in parsed:
        if kind == 'q':
            out.append(v)
        else:
            out.append(v)
    return out


def solve(data):
    text = data.get('text', '')
    lines = _join_lines(text)

    # ordered sections: name -> {'fields': dict key -> items(list), 'order': list keys}
    section_order = []
    sections = {}

    def ensure_section(name):
        if name not in sections:
            sections[name] = {'keys': {}, 'order': []}
            section_order.append(name)
        return sections[name]

    ensure_section('')
    current = ''
    errors = []

    for lineno, raw in lines:
        stripped_comment = _strip_comment(raw)
        line = stripped_comment.strip(' ')
        if line == '':
            continue

        if line.startswith('['):
            if not line.endswith(']') or len(line) < 2:
                errors.append(lineno)
                continue
            name = line[1:-1].strip(' ')
            if not _NAME_RE.match(name):
                errors.append(lineno)
                continue
            ensure_section(name)
            current = name
            continue

        # field
        eq = line.find('=')
        if eq == -1:
            errors.append(lineno)
            continue
        plus = False
        key_part = line[:eq]
        if key_part.endswith('+'):
            plus = True
            key_part = key_part[:-1]
        key = key_part.strip(' ')
        if not _NAME_RE.match(key):
            errors.append(lineno)
            continue
        key = key.lower()
        value_str = line[eq + 1:]
        items = _parse_value(value_str)
        if items is None:
            errors.append(lineno)
            continue

        sec = ensure_section(current)
        if plus:
            if key in sec['keys']:
                sec['keys'][key].extend(items)
            else:
                sec['keys'][key] = list(items)
                sec['order'].append(key)
        else:
            if items:
                if key in sec['keys']:
                    del sec['keys'][key]
                    sec['order'].remove(key)
                sec['keys'][key] = list(items)
                sec['order'].append(key)
            else:
                if key in sec['keys']:
                    del sec['keys'][key]
                    sec['order'].remove(key)

    out_sections = []
    for name in section_order:
        sec = sections[name]
        if not sec['order']:
            continue
        fields = [{'key': k, 'items': sec['keys'][k]} for k in sec['order']]
        out_sections.append({'name': name, 'fields': fields})

    return {'sections': out_sections, 'errors': sorted(errors)}
