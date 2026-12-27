import json
import re

NAME_RE = re.compile(r'^[A-Za-z0-9._-]+$')

def solve(data):
    text = data["text"]
    lines = text.split("\n") if text != "" else [""]
    if text == "":
        lines = []
    else:
        lines = text.split("\n")

    # Join continued lines
    joined = []  # list of (line_number_of_first, content)
    i = 0
    n = len(lines)
    while i < n:
        start_num = i + 1
        cur = lines[i]
        i += 1
        while cur.endswith("\\") and i < n:
            # remove backslash, join with next line (strip leading spaces of next)
            cur = cur[:-1]
            nxt = lines[i]
            i += 1
            # strip leading spaces of next line
            j = 0
            while j < len(nxt) and nxt[j] == ' ':
                j += 1
            nxt = nxt[j:]
            cur = cur + nxt
        if cur.endswith("\\") and i >= n:
            # last line of file, backslash only removed
            cur = cur[:-1]
        joined.append((start_num, cur))

    def strip_comment(s):
        # process char by char, track quote state
        result = []
        in_quote = False
        k = 0
        L = len(s)
        while k < L:
            c = s[k]
            if in_quote:
                result.append(c)
                if c == '"':
                    in_quote = False
                k += 1
                continue
            else:
                if c == '"':
                    in_quote = True
                    result.append(c)
                    k += 1
                    continue
                if c == '#':
                    if k == 0 or s[k-1] == ' ':
                        # comment starts here
                        break
                    else:
                        result.append(c)
                        k += 1
                        continue
                else:
                    result.append(c)
                    k += 1
                    continue
        return "".join(result)

    errors = []
    sections_order = []  # names in order of first appearance
    sections_fields = {}  # name -> dict key-> list of items (order preserved via separate list)
    sections_field_order = {}  # name -> list of keys in order

    cur_section = ""
    sections_order.append("")
    sections_fields[""] = {}
    sections_field_order[""] = []

    def parse_items(value_str):
        # returns list of items or None if invalid
        items = []
        k = 0
        L = len(value_str)
        while True:
            # skip leading spaces handled by stripping per item after split
            # find next item boundary: comma not in quotes
            start = k
            in_quote = False
            item_start = k
            # parse one item
            # first skip nothing, we need to find the item from k to next comma(not in quote) or end
            buf = []
            is_quoted_item = False
            pos = k
            # Determine if item starts with a quote (after stripping leading spaces)
            # We need to strip leading spaces first
            p = pos
            while p < L and value_str[p] == ' ':
                p += 1
            if p < L and value_str[p] == '"':
                is_quoted_item = True
                p += 1
                content = []
                closed = False
                while p < L:
                    if value_str[p] == '"':
                        if p + 1 < L and value_str[p+1] == '"':
                            content.append('"')
                            p += 2
                            continue
                        else:
                            closed = True
                            p += 1
                            break
                    else:
                        content.append(value_str[p])
                        p += 1
                if not closed:
                    return None
                # after closing quote, only spaces allowed until comma or end
                q = p
                while q < L and value_str[q] == ' ':
                    q += 1
                if q < L and value_str[q] != ',':
                    return None
                item_val = "".join(content)
                items.append(item_val)
                if q < L:
                    # it's a comma
                    k = q + 1
                else:
                    k = q
                    break
            else:
                # unquoted item: read until comma (not in quote) or end
                # but can't contain a quote at all
                q = p
                buf2 = []
                while q < L and value_str[q] != ',':
                    buf2.append(value_str[q])
                    q += 1
                raw = "".join(buf2)
                if '"' in raw:
                    return None
                stripped = raw.strip(' ')
                if stripped != "":
                    items.append(stripped)
                if q < L:
                    k = q + 1
                else:
                    k = q
                    break
            if k > L:
                break
        return items

    for (lineno, raw) in joined:
        after_comment = strip_comment(raw)
        stripped = after_comment.strip(' ')
        if stripped == "":
            continue
        if stripped[0] == '[':
            if stripped[-1] != ']':
                errors.append(lineno)
                continue
            name = stripped[1:-1].strip(' ')
            if not NAME_RE.match(name):
                errors.append(lineno)
                continue
            if name not in sections_fields:
                sections_order.append(name)
                sections_fields[name] = {}
                sections_field_order[name] = []
            cur_section = name
            continue
        # field line
        eq_idx = stripped.find('=')
        if eq_idx == -1:
            errors.append(lineno)
            continue
        key_part = stripped[:eq_idx]
        op = '='
        if key_part.endswith('+'):
            op = '+='
            key_part = key_part[:-1]
        key = key_part.strip(' ')
        key_lower = key.lower()
        if not NAME_RE.match(key_lower):
            errors.append(lineno)
            continue
        value_str = stripped[eq_idx+1:]
        items = parse_items(value_str)
        if items is None:
            errors.append(lineno)
            continue
        sec_fields = sections_fields[cur_section]
        sec_order = sections_field_order[cur_section]
        if op == '=':
            if len(items) == 0:
                if key_lower in sec_fields:
                    del sec_fields[key_lower]
                    sec_order.remove(key_lower)
            else:
                if key_lower in sec_fields:
                    sec_order.remove(key_lower)
                sec_fields[key_lower] = items
                sec_order.append(key_lower)
        else:  # +=
            if len(items) == 0:
                pass
            else:
                if key_lower in sec_fields:
                    sec_fields[key_lower] = sec_fields[key_lower] + items
                else:
                    sec_fields[key_lower] = items
                    sec_order.append(key_lower)

    out_sections = []
    for name in sections_order:
        order = sections_field_order[name]
        if len(order) == 0:
            continue
        fields = []
        for k in order:
            fields.append({"key": k, "items": sections_fields[name][k]})
        out_sections.append({"name": name, "fields": fields})

    errors.sort()
    return {"sections": out_sections, "errors": errors}
