import re

def solve(data):
    text = data["text"]
    
    if text == "":
        lines = []
    else:
        lines = text.split("\n")
    
    # Join continued lines, tracking line numbers
    joined = []  # list of (line_number, content)
    i = 0
    n = len(lines)
    while i < n:
        start_num = i + 1
        cur = lines[i]
        i += 1
        while cur.endswith("\\") and not cur.endswith("\\\\"):
            # remove trailing backslash
            cur = cur[:-1]
            if i < n:
                nxt = lines[i]
                i += 1
                # strip leading spaces of next line
                nxt_stripped = nxt.lstrip(" ")
                cur = cur + nxt_stripped
            else:
                # backslash at end of last line, just remove it, no more lines
                break
        joined.append((start_num, cur))
    
    name_re = re.compile(r'^[A-Za-z0-9_.\-]+$')
    
    def strip_comment(s):
        # process char by char, quoted text runs from " to next "
        result = []
        in_quote = False
        i = 0
        L = len(s)
        while i < L:
            c = s[i]
            if in_quote:
                result.append(c)
                if c == '"':
                    in_quote = False
                i += 1
            else:
                if c == '"':
                    in_quote = True
                    result.append(c)
                    i += 1
                elif c == '#':
                    if i == 0 or s[i-1] == ' ':
                        # comment starts here
                        break
                    else:
                        result.append(c)
                        i += 1
                else:
                    result.append(c)
                    i += 1
        return ''.join(result)
    
    def parse_items(s):
        # s is the value part, split by commas (commas in quotes don't separate)
        # returns (items, ok) ok=False if invalid quoting
        items = []
        i = 0
        L = len(s)
        cur_start = 0
        # we need to split on commas not in quotes
        parts = []
        i = 0
        buf = []
        in_quote = False
        while i < L:
            c = s[i]
            if in_quote:
                buf.append(c)
                i += 1
            else:
                if c == ',':
                    parts.append(''.join(buf))
                    buf = []
                    i += 1
                elif c == '"':
                    in_quote = True
                    buf.append(c)
                    i += 1
                else:
                    buf.append(c)
                    i += 1
        parts.append(''.join(buf))
        
        result_items = []
        for part in parts:
            p = part.strip(" ")
            if p == "":
                continue
            if p.startswith('"'):
                # must end with " and parse quoted content
                if len(p) < 2 or not p.endswith('"'):
                    return None, False
                inner = p[1:-1]
                # parse inner: "" -> ", single " not allowed
                out = []
                j = 0
                IL = len(inner)
                while j < IL:
                    ch = inner[j]
                    if ch == '"':
                        if j + 1 < IL and inner[j+1] == '"':
                            out.append('"')
                            j += 2
                        else:
                            return None, False
                    else:
                        out.append(ch)
                        j += 1
                result_items.append(''.join(out))
            else:
                if '"' in p:
                    return None, False
                result_items.append(p)
        return result_items, True
    
    sections_order = []  # list of names in order
    sections_data = {}  # name -> dict key->items, and key order list
    sections_keys_order = {}  # name -> list of keys in order
    
    cur_section = ""
    errors = []
    
    # ensure empty section exists conceptually but only output if has keys at end
    if "" not in sections_data:
        sections_data[""] = {}
        sections_keys_order[""] = []
        sections_order.append("")
    
    for lineno, content in joined:
        # strip comment
        stripped = strip_comment(content)
        s = stripped.strip(" ")
        if s == "":
            continue
        
        if s.startswith("["):
            if not s.endswith("]"):
                errors.append(lineno)
                continue
            inner = s[1:-1].strip(" ")
            if not name_re.match(inner):
                errors.append(lineno)
                continue
            name = inner
            if name not in sections_data:
                sections_data[name] = {}
                sections_keys_order[name] = []
                sections_order.append(name)
            cur_section = name
            continue
        
        # field line
        # find first '=' 
        eq_idx = s.find("=")
        if eq_idx == -1:
            errors.append(lineno)
            continue
        
        if eq_idx > 0 and s[eq_idx-1] == '+':
            op = "+="
            key_part = s[:eq_idx-1]
        else:
            op = "="
            key_part = s[:eq_idx]
        
        value_part = s[eq_idx+1:]
        
        key = key_part.strip(" ")
        key_lower = key.lower()
        if not name_re.match(key_lower):
            errors.append(lineno)
            continue
        
        items, ok = parse_items(value_part)
        if not ok:
            errors.append(lineno)
            continue
        
        sec = sections_data[cur_section]
        order = sections_keys_order[cur_section]
        
        if op == "=":
            if key_lower in sec:
                if len(items) == 0:
                    del sec[key_lower]
                    order.remove(key_lower)
                else:
                    sec[key_lower] = items
                    order.remove(key_lower)
                    order.append(key_lower)
            else:
                if len(items) == 0:
                    pass  # removing non-existent key, no effect
                else:
                    sec[key_lower] = items
                    order.append(key_lower)
        else:  # +=
            if key_lower in sec:
                if len(items) > 0:
                    sec[key_lower] = sec[key_lower] + items
                # keeps its place, no reorder
            else:
                if len(items) > 0:
                    sec[key_lower] = items
                    order.append(key_lower)
    
    out_sections = []
    for name in sections_order:
        order = sections_keys_order[name]
        if len(order) == 0:
            continue
        sec = sections_data[name]
        fields = []
        for k in order:
            fields.append({"key": k, "items": sec[k]})
        out_sections.append({"name": name, "fields": fields})
    
    errors.sort()
    
    return {"sections": out_sections, "errors": errors}
