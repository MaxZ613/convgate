import re
import json

def solve(data):
    text = data["text"]
    if text == "":
        lines = []
    else:
        lines = text.split("\n")
    
    # Join continued lines
    joined = []  # list of (line_number, content)
    i = 0
    n = len(lines)
    while i < n:
        start_num = i + 1
        cur = lines[i]
        i += 1
        while cur.endswith("\\") and i < n:
            cur = cur[:-1] + lines[i].lstrip(" ")
            i += 1
        if cur.endswith("\\") and i >= n:
            # last line of file, just remove backslash
            cur = cur[:-1]
        joined.append((start_num, cur))
    
    name_re = re.compile(r'^[A-Za-z0-9._-]+$')
    
    sections_order = []  # list of names in order
    sections_data = {}  # name -> {"fields_order": [keys...], "fields": {key: items}}
    errors = []
    
    cur_section = ""
    if cur_section not in sections_data:
        sections_data[cur_section] = {"order": [], "items": {}}
        sections_order.append(cur_section)
    
    def process_comment_and_strip(line):
        # remove comments: # outside quotes, first char or after space
        result = []
        in_quotes = False
        j = 0
        L = len(line)
        while j < L:
            c = line[j]
            if c == '"':
                in_quotes = not in_quotes
                result.append(c)
                j += 1
            elif c == '#' and not in_quotes:
                if j == 0 or line[j-1] == ' ':
                    # comment starts here
                    break
                else:
                    result.append(c)
                    j += 1
            else:
                result.append(c)
                j += 1
        s = ''.join(result)
        return s.strip()
    
    def parse_items(value_str):
        # parse comma separated items, respecting quotes
        # returns None if error, else list of items
        items = []
        j = 0
        L = len(value_str)
        while j <= L:
            # find next comma outside quotes, or end
            start = j
            in_q = False
            k = j
            while k < L:
                c = value_str[k]
                if c == '"':
                    in_q = not in_q
                    k += 1
                elif c == ',' and not in_q:
                    break
                else:
                    k += 1
            if in_q:
                # unterminated quote - error
                return None
            piece = value_str[start:k]
            # parse this piece as an item
            stripped = piece.strip()
            if stripped == "":
                # empty item, skip (not included) unless it was quoted... 
                # but if originally empty (no chars at all even before strip), it's just empty -> skip
                pass
            else:
                if stripped[0] == '"':
                    # must end with a quote
                    if len(stripped) < 2 or stripped[-1] != '"':
                        return None
                    inner = stripped[1:-1]
                    # inner can't start/end mid - need to parse escaped quotes
                    # check that inner has no single unescaped quotes causing issues
                    # process "" -> "
                    # validate: scan inner, any " must be part of a pair ""
                    res_chars = []
                    m = 0
                    IL = len(inner)
                    ok = True
                    while m < IL:
                        if inner[m] == '"':
                            if m + 1 < IL and inner[m+1] == '"':
                                res_chars.append('"')
                                m += 2
                            else:
                                ok = False
                                break
                        else:
                            res_chars.append(inner[m])
                            m += 1
                    if not ok:
                        return None
                    items.append(''.join(res_chars))
                else:
                    # can't contain any double quote
                    if '"' in stripped:
                        return None
                    items.append(stripped)
            j = k + 1
            if k >= L:
                break
        return items
    
    for lineno, raw in joined:
        s = process_comment_and_strip(raw)
        if s == "":
            continue
        if s[0] == '[':
            # header
            if s[-1] != ']':
                errors.append(lineno)
                continue
            name = s[1:-1].strip()
            if not name_re.match(name):
                errors.append(lineno)
                continue
            if name not in sections_data:
                sections_data[name] = {"order": [], "items": {}}
                sections_order.append(name)
            cur_section = name
            continue
        else:
            # field
            # find first = outside quotes
            in_q = False
            eq_pos = -1
            for idx, c in enumerate(s):
                if c == '"':
                    in_q = not in_q
                elif c == '=' and not in_q:
                    eq_pos = idx
                    break
            if eq_pos == -1:
                errors.append(lineno)
                continue
            # check +=
            is_append = False
            key_part = s[:eq_pos]
            if key_part.endswith('+'):
                is_append = True
                key_part = key_part[:-1]
            key = key_part.strip().lower()
            if not name_re.match(key):
                errors.append(lineno)
                continue
            value_str = s[eq_pos+1:]
            items = parse_items(value_str)
            if items is None:
                errors.append(lineno)
                continue
            sec = sections_data[cur_section]
            if not is_append:
                if len(items) == 0:
                    # remove key
                    if key in sec["items"]:
                        sec["order"].remove(key)
                        del sec["items"][key]
                else:
                    if key in sec["items"]:
                        sec["order"].remove(key)
                    sec["order"].append(key)
                    sec["items"][key] = items
            else:
                if len(items) == 0:
                    continue
                if key in sec["items"]:
                    sec["items"][key] = sec["items"][key] + items
                else:
                    sec["order"].append(key)
                    sec["items"][key] = items
    
    out_sections = []
    for name in sections_order:
        sec = sections_data[name]
        if len(sec["order"]) == 0:
            continue
        fields = []
        for k in sec["order"]:
            fields.append({"key": k, "items": sec["items"][k]})
        out_sections.append({"name": name, "fields": fields})
    
    errors.sort()
    return {"sections": out_sections, "errors": errors}
