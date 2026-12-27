import re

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
        while cur.endswith("\\") and i + 1 < n:
            cur = cur[:-1]
            i += 1
            nxt = lines[i]
            # remove spaces at start of next line
            nxt_stripped = nxt.lstrip(" ")
            cur = cur + nxt_stripped
        if cur.endswith("\\"):
            cur = cur[:-1]
        joined.append((start_num, cur))
        i += 1
    
    name_re = re.compile(r'^[A-Za-z0-9_.\-]+$')
    
    def strip_comment(s):
        # process quotes to find # outside quotes
        result = []
        in_quote = False
        idx = 0
        L = len(s)
        out_chars = []
        prev_char = None
        j = 0
        while j < L:
            c = s[j]
            if in_quote:
                out_chars.append(c)
                if c == '"':
                    in_quote = False
                j += 1
                continue
            else:
                if c == '"':
                    in_quote = True
                    out_chars.append(c)
                    j += 1
                    continue
                if c == '#':
                    if j == 0 or s[j-1] == ' ':
                        # comment starts here
                        break
                    else:
                        out_chars.append(c)
                        j += 1
                        continue
                out_chars.append(c)
                j += 1
        return ''.join(out_chars)
    
    def parse_items(value_str):
        # returns list of items or None if error
        items = []
        j = 0
        L = len(value_str)
        while True:
            # find next comma, respecting quotes
            start = j
            in_q = False
            k = j
            item_str = None
            while k < L:
                c = value_str[k]
                if in_q:
                    if c == '"':
                        in_q = False
                    k += 1
                else:
                    if c == '"':
                        in_q = True
                        k += 1
                    elif c == ',':
                        break
                    else:
                        k += 1
            raw = value_str[start:k]
            items.append(raw)
            if k >= L:
                break
            j = k + 1
        
        result = []
        for raw in items:
            s = raw.strip(" ")
            if s == "":
                continue
            if s.startswith('"'):
                if len(s) < 2 or not s.endswith('"'):
                    return None
                inner = s[1:-1]
                # check validity: no lone quotes, "" -> "
                out = []
                m = 0
                ML = len(inner)
                valid = True
                while m < ML:
                    if inner[m] == '"':
                        if m + 1 < ML and inner[m+1] == '"':
                            out.append('"')
                            m += 2
                        else:
                            valid = False
                            break
                    else:
                        out.append(inner[m])
                        m += 1
                if not valid:
                    return None
                result.append(''.join(out))
            else:
                if '"' in s:
                    return None
                result.append(s)
        return result
    
    sections_order = []
    sections_map = {}  # name -> list of (key, items) maintaining order, dict for lookup
    sections_fields_order = {}  # name -> list of keys in order
    sections_fields_data = {}  # name -> dict key->items
    
    errors = []
    
    current_section = ""
    if current_section not in sections_map:
        sections_order.append(current_section)
        sections_fields_order[current_section] = []
        sections_fields_data[current_section] = {}
    
    for line_num, raw_line in joined:
        line = strip_comment(raw_line)
        line = line.strip(" ")
        if line == "":
            continue
        
        if line.startswith("["):
            if not line.endswith("]"):
                errors.append(line_num)
                continue
            inner = line[1:-1].strip(" ")
            if not name_re.match(inner):
                errors.append(line_num)
                continue
            # valid section header
            current_section = inner
            if current_section not in sections_fields_order:
                sections_order.append(current_section)
                sections_fields_order[current_section] = []
                sections_fields_data[current_section] = {}
            continue
        
        # field line
        eq_idx = line.find("=")
        if eq_idx == -1:
            errors.append(line_num)
            continue
        
        is_plus = False
        key_end = eq_idx
        if eq_idx > 0 and line[eq_idx - 1] == '+':
            is_plus = True
            key_end = eq_idx - 1
        
        key_part = line[:key_end].strip(" ")
        value_part = line[eq_idx+1:]
        
        if key_part == "":
            errors.append(line_num)
            continue
        
        key_lower = key_part.lower()
        if not name_re.match(key_lower):
            errors.append(line_num)
            continue
        
        items = parse_items(value_part)
        if items is None:
            errors.append(line_num)
            continue
        
        fo = sections_fields_order[current_section]
        fd = sections_fields_data[current_section]
        
        if is_plus:
            if len(items) == 0:
                # no change
                pass
            else:
                if key_lower in fd:
                    fd[key_lower] = fd[key_lower] + items
                else:
                    fd[key_lower] = items
                    fo.append(key_lower)
        else:
            if len(items) == 0:
                if key_lower in fd:
                    del fd[key_lower]
                    fo.remove(key_lower)
            else:
                if key_lower in fd:
                    fo.remove(key_lower)
                fd[key_lower] = items
                fo.append(key_lower)
    
    out_sections = []
    for sname in sections_order:
        fo = sections_fields_order[sname]
        if len(fo) == 0:
            continue
        fd = sections_fields_data[sname]
        fields = []
        for k in fo:
            fields.append({"key": k, "items": fd[k]})
        out_sections.append({"name": sname, "fields": fields})
    
    errors_sorted = sorted(errors)
    
    return {"sections": out_sections, "errors": errors_sorted}
