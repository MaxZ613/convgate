import json, re

def solve(data):
    text = data["text"]
    if text == "":
        lines = []
    else:
        lines = text.split("\n")
    
    # Join continued lines, track original starting line number
    joined = []  # list of (start_line_no, content)
    i = 0
    n = len(lines)
    while i < n:
        start = i + 1
        cur = lines[i]
        i += 1
        while cur.endswith("\\"):
            cur = cur[:-1]
            if i < n:
                nxt = lines[i]
                i += 1
                nxt = nxt.lstrip(" ")
                cur = cur + nxt
            else:
                break
        joined.append((start, cur))
    
    name_re = re.compile(r'^[A-Za-z0-9._\-]+$')
    
    sections_order = []  # list of names in order of first appearance
    sections_fields = {}  # name -> dict key-> items (ordered)
    errors = []
    
    cur_section = ""
    
    def ensure_section(name):
        if name not in sections_fields:
            sections_fields[name] = {}
            sections_order.append(name)
    
    ensure_section("")
    
    for lineno, raw in joined:
        # strip comments respecting quotes
        s = raw
        result_chars = []
        in_quote = False
        idx = 0
        L = len(s)
        comment_start = None
        prev_char = None
        while idx < L:
            c = s[idx]
            if in_quote:
                result_chars.append(c)
                if c == '"':
                    in_quote = False
                idx += 1
                continue
            else:
                if c == '"':
                    in_quote = True
                    result_chars.append(c)
                    idx += 1
                    continue
                elif c == '#':
                    if idx == 0 or s[idx-1] == ' ':
                        comment_start = idx
                        break
                    else:
                        result_chars.append(c)
                        idx += 1
                        continue
                else:
                    result_chars.append(c)
                    idx += 1
                    continue
        if comment_start is not None:
            line_content = ''.join(result_chars)
        else:
            line_content = ''.join(result_chars)
        
        line_content = line_content.strip(" ")
        
        if line_content == "":
            continue
        
        if line_content.startswith("["):
            # header
            if line_content.endswith("]"):
                inner = line_content[1:-1].strip(" ")
                if name_re.match(inner):
                    ensure_section(inner)
                    cur_section = inner
                else:
                    errors.append(lineno)
            else:
                errors.append(lineno)
            continue
        
        # field
        # find first '=' outside quotes
        eq_idx = None
        in_q = False
        for idx2, c in enumerate(line_content):
            if c == '"':
                in_q = not in_q
            elif c == '=' and not in_q:
                eq_idx = idx2
                break
        
        if eq_idx is None:
            errors.append(lineno)
            continue
        
        key_part = line_content[:eq_idx]
        op = "="
        if key_part.endswith("+"):
            op = "+="
            key_part = key_part[:-1]
        
        key = key_part.strip(" ")
        
        if not name_re.match(key):
            errors.append(lineno)
            continue
        
        key_lower = key.lower()
        
        value_part = line_content[eq_idx+1:]
        
        # parse items
        items = []
        valid = True
        
        # split by commas outside quotes
        raw_items = []
        cur_item = []
        in_q = False
        idx2 = 0
        VL = len(value_part)
        while idx2 < VL:
            c = value_part[idx2]
            if in_q:
                cur_item.append(c)
                if c == '"':
                    in_q = False
                idx2 += 1
            else:
                if c == '"':
                    in_q = True
                    cur_item.append(c)
                    idx2 += 1
                elif c == ',':
                    raw_items.append(''.join(cur_item))
                    cur_item = []
                    idx2 += 1
                else:
                    cur_item.append(c)
                    idx2 += 1
        raw_items.append(''.join(cur_item))
        
        if value_part.strip(" ") == "":
            raw_items = []
        
        for ri in raw_items:
            stripped = ri.strip(" ")
            if stripped == "":
                continue
            if stripped.startswith('"'):
                # must end with a quote, and properly formatted
                if len(stripped) < 2 or not stripped.endswith('"'):
                    valid = False
                    break
                inner = stripped[1:-1]
                # process doubled quotes, check no single stray quote
                out = []
                j = 0
                ok = True
                while j < len(inner):
                    if inner[j] == '"':
                        if j+1 < len(inner) and inner[j+1] == '"':
                            out.append('"')
                            j += 2
                        else:
                            ok = False
                            break
                    else:
                        out.append(inner[j])
                        j += 1
                if not ok:
                    valid = False
                    break
                items.append(''.join(out))
            else:
                if '"' in stripped:
                    valid = False
                    break
                items.append(stripped)
        
        if not valid:
            errors.append(lineno)
            continue
        
        ensure_section(cur_section)
        fields = sections_fields[cur_section]
        
        if op == "=":
            if len(items) == 0:
                if key_lower in fields:
                    del fields[key_lower]
            else:
                if key_lower in fields:
                    del fields[key_lower]
                fields[key_lower] = items
        else:
            if len(items) == 0:
                pass
            else:
                if key_lower in fields:
                    fields[key_lower] = fields[key_lower] + items
                else:
                    fields[key_lower] = items
    
    out_sections = []
    for name in sections_order:
        fields = sections_fields[name]
        if len(fields) == 0:
            continue
        field_list = []
        for k, v in fields.items():
            field_list.append({"key": k, "items": v})
        out_sections.append({"name": name, "fields": field_list})
    
    errors.sort()
    
    return {"sections": out_sections, "errors": errors}
