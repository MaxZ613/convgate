import re

_NAME_RE = re.compile(r'^[A-Za-z0-9_.\-]+$')


def _join_lines(text):
    """Return list of (line_number, joined_text). Handles backslash continuation."""
    raw = text.split("\n")
    result = []
    i = 0
    n = len(raw)
    while i < n:
        start = i + 1
        line = raw[i]
        i += 1
        while line.endswith("\\") and i < n:
            # remove trailing backslash, then strip leading spaces of next line
            line = line[:-1] + raw[i].lstrip(" ")
            i += 1
        if line.endswith("\\") and i >= n:
            # backslash at end of last line of the file is removed
            line = line[:-1]
        result.append((start, line))
    return result


def _strip_comment(line):
    """Remove comment, respecting quoted text."""
    in_q = False
    out = []
    j = 0
    L = len(line)
    while j < L:
        c = line[j]
        if in_q:
            out.append(c)
            if c == '"':
                in_q = False
            j += 1
            continue
        if c == '"':
            in_q = True
            out.append(c)
            j += 1
            continue
        if c == '#':
            at_start = (j == 0)
            after_space = (j > 0 and line[j - 1] == ' ')
            if at_start or after_space:
                break
        out.append(c)
        j += 1
    return "".join(out)


def _split_items(s):
    """Split value string on commas outside quotes. Returns list of items or None on error."""
    # tokenize into raw segments respecting quotes
    segments = []
    cur = []
    in_q = False
    j = 0
    L = len(s)
    while j < L:
        c = s[j]
        if in_q:
            if c == '"':
                if j + 1 < L and s[j + 1] == '"':
                    cur.append('""')
                    j += 2
                    continue
                in_q = False
            cur.append(c)
            j += 1
            continue
        if c == '"':
            in_q = True
            cur.append(c)
            j += 1
            continue
        if c == ',':
            segments.append("".join(cur))
            cur = []
            j += 1
            continue
        cur.append(c)
        j += 1
    if in_q:
        return None
    segments.append("".join(cur))

    items = []
    for seg in segments:
        seg = seg.strip(" ")
        if seg.startswith('"'):
            # must be a fully quoted item
            if len(seg) < 2 or not seg.endswith('"'):
                return None
            inner = seg[1:-1]
            # validate inner: double quotes must come in pairs
            k = 0
            buf = []
            ok = True
            while k < len(inner):
                if inner[k] == '"':
                    if k + 1 < len(inner) and inner[k + 1] == '"':
                        buf.append('"')
                        k += 2
                        continue
                    ok = False
                    break
                buf.append(inner[k])
                k += 1
            if not ok:
                return None
            items.append("".join(buf))
        else:
            if '"' in seg:
                return None
            if seg == "":
                continue
            items.append(seg)
    return items


def _parse_line(line):
    """
    Returns one of:
      ('blank',)
      ('header', name) or None on error
      ('field', key, op, items) or None on error
    """
    stripped = line.strip(" ")
    if stripped == "":
        return ("blank",)
    if stripped.startswith("["):
        if not stripped.endswith("]") or len(stripped) < 2:
            return None
        name = stripped[1:-1].strip(" ")
        if not _NAME_RE.match(name):
            return None
        return ("header", name)
    # field: find first '=' not inside quotes? Spec says first '=' on the line.
    idx = line.find("=")
    if idx < 0:
        return None
    before = line[:idx]
    after = line[idx + 1:]
    op = "="
    if before.endswith("+"):
        op = "+="
        before = before[:-1]
    key = before.strip(" ")
    if not _NAME_RE.match(key):
        return None
    items = _split_items(after)
    if items is None:
        return None
    return ("field", key.lower(), op, items)


def solve(data):
    text = data.get("text", "")
    sections = {}          # name -> dict key -> list(items), ordered
    order = []             # section name order of first appearance
    cur_name = ""
    sections[cur_name] = {}
    order.append(cur_name)
    errors = []

    for lineno, joined in _join_lines(text):
        content = _strip_comment(joined)
        parsed = _parse_line(content)
        if parsed is None:
            errors.append(lineno)
            continue
        kind = parsed[0]
        if kind == "blank":
            continue
        if kind == "header":
            name = parsed[1]
            cur_name = name
            if name not in sections:
                sections[name] = {}
                order.append(name)
            continue
        _, key, op, items = parsed
        sec = sections[cur_name]
        if op == "=":
            if items:
                if key in sec:
                    del sec[key]
                sec[key] = list(items)
            else:
                if key in sec:
                    del sec[key]
        else:  # +=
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
