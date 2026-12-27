import re

def solve(data):
    text = data["text"]
    lines = text.split("\n") if text != "" else [""]
    if text == "":
        lines = []
    
    # Join lines with backslash continuation
    joined = []  # list of (line_number, content)
    i = 0
    n = len(lines)
    while i < n:
        start_num = i + 1
        cur = lines[i]
        while cur.endswith("\\"):
            cur = cur[:-1]
            i += 1
            if i >= n:
                break
            nxt = lines[i]
            # remove spaces at start of next line
            nxt_stripped = nxt.lstrip(" ")
            cur = cur + nxt_stripped
        joined.append((start_num, cur))
        i += 1
    
    name_re = re.compile(r'^[A-Za-z0-9._-]+$')
    
    sections_order = []  # list of names in order of first appearance
    sections_data = {}  # name -> list of (key, items) maintaining order, dict key->index
    sections_fields_order = {}  # name -> list of keys in order
    sections_fields_items = {}  # name -> dict key -> items list
    
    errors = []
    
    current_section = ""
    
    def ensure_section(name):
        if name not in sections_data:
            sections_order.append(name)
            sections_fields_order[name] = []
            sections_fields_items[name] = {}
    
    ensure_section("")
    
    for lineno, content in joined:
        # process comments: find # that starts comment outside quotes
        # scan char by char, track quote state
        result_chars = []
        in_quote = False
        idx = 0
        L = len(content)
        comment_start = None
        j = 0
        while j < L:
            c = content[j]
            if in_quote:
                if c == '"':
                    in_quote = False
                result_chars.append(c)
                j += 1
            else:
                if c == '"':
                    in_quote = True
                    result_chars.append(c)
                    j += 1
                elif c == '#':
                    if j == 0 or content[j-1] == ' ':
                        comment_start = j
                        break
                    else:
                        result_chars.append(c)
                        j += 1
                else:
                    result_chars.append(c)
                    j += 1
        
        line_content = "".join(result_chars)
        line_content = line_content.strip(" ")
        
        if line_content == "":
            continue
        
        if line_content.startswith("["):
            if line_content.endswith("]"):
                inner = line_content[1:-1].strip(" ")
                if name_re.match(inner):
                    ensure_section(inner)
                    current_section = inner
                else:
                    errors.append(lineno)
            else:
                errors.append(lineno)
            continue
        
        # field line: find first = outside quotes
        eq_idx = None
        in_q = False
        for j2 in range(len(line_content)):
            c = line_content[j2]
            if in_q:
                if c == '"':
                    in_q = False
            else:
                if c == '"':
                    in_q = True
                elif c == '=':
                    eq_idx = j2
                    break
        
        if eq_idx is None:
            errors.append(lineno)
            continue
        
        key_part = line_content[:eq_idx]
        is_append = False
        if key_part.endswith("+"):
            is_append = True
            key_part = key_part[:-1]
        
        key = key_part.strip(" ")
        key_lower = key.lower()
        
        if not name_re.match(key_lower):
            errors.append(lineno)
            continue
        
        value_part = line_content[eq_idx+1:]
        
        # parse items
        items = []
        valid = True
        pos = 0
        VL = len(value_part)
        cur_item_start = 0
        
        # split by commas outside quotes, but need to validate each item per rules
        # Let's tokenize items manually
        tokens = []
        buf_start = 0
        in_q2 = False
        k = 0
        while k < VL:
            c = value_part[k]
            if in_q2:
                if c == '"':
                    in_q2 = False
                k += 1
            else:
                if c == '"':
                    in_q2 = True
                    k += 1
                elif c == ',':
                    tokens.append(value_part[buf_start:k])
                    buf_start = k+1
                    k += 1
                else:
                    k += 1
        tokens.append(value_part[buf_start:VL])
        
        for tok in tokens:
            t = tok.strip(" ")
            if t == "":
                continue
            if t.startswith('"'):
                # must end with " and be properly formed
                if len(t) < 2 or not t.endswith('"'):
                    valid = False
                    break
                inner = t[1:-1]
                # inner must not contain a single unescaped quote, "" means one quote
                # process inner: replace "" with ", check no lone "
                res = []
                m = 0
                ok = True
                while m < len(inner):
                    if inner[m] == '"':
                        if m+1 < len(inner) and inner[m+1] == '"':
                            res.append('"')
                            m += 2
                        else:
                            ok = False
                            break
                    else:
                        res.append(inner[m])
                        m += 1
                if not ok:
                    valid = False
                    break
                items.append("".join(res))
            else:
                if '"' in t:
                    valid = False
                    break
                items.append(t)
        
        if not valid:
            errors.append(lineno)
            continue
        
        sec = current_section
        ensure_section(sec)
        
        if is_append:
            if not items:
                pass
            else:
                if key_lower in sections_fields_items[sec]:
                    sections_fields_items[sec][key_lower].extend(items)
                else:
                    sections_fields_order[sec].append(key_lower)
                    sections_fields_items[sec][key_lower] = list(items)
        else:
            if key_lower in sections_fields_items[sec]:
                # remove from order, re-add at end if items non-empty
                sections_fields_order[sec].remove(key_lower)
                del sections_fields_items[sec][key_lower]
            if items:
                sections_fields_order[sec].append(key_lower)
                sections_fields_items[sec][key_lower] = list(items)
    
    out_sections = []
    for name in sections_order:
        fkeys = sections_fields_order[name]
        if not fkeys:
            continue
        fields = []
        for k in fkeys:
            fields.append({"key": k, "items": sections_fields_items[name][k]})
        out_sections.append({"name": name, "fields": fields})
    
    errors_sorted = sorted(errors)
    
    return {"sections": out_sections, "errors": errors_sorted}
