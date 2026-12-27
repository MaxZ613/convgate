import re

NAME_RE = re.compile(r'^[A-Za-z0-9._-]+$')

def solve(data):
    text = data["text"]
    
    if text == "":
        lines = []
    else:
        lines = text.split("\n")
    
    # Join continued lines
    joined = []  # list of (line_no, content)
    i = 0
    n = len(lines)
    while i < n:
        start_no = i + 1
        content = lines[i]
        while content.endswith("\\"):
            content = content[:-1]
            i += 1
            if i >= n:
                break
            nxt = lines[i]
            nxt = nxt.lstrip(" ")
            content = content + nxt
        joined.append((start_no, content))
        i += 1
    
    sections_order = []
    sections_map = {}  # name -> dict: key -> list of items (ordered dict via Python dict)
    section_keys_order = {}  # name -> list of keys in order
    
    errors = []
    
    current_section = ""
    # ensure empty section exists conceptually but only output if has keys at end
    
    def ensure_section(name):
        if name not in sections_map:
            sections_map[name] = {}
            section_keys_order[name] = []
            sections_order.append(name)
    
    ensure_section("")
    
    for line_no, raw in joined:
        # process comments and quotes
        s = raw
        out_chars = []
        j = 0
        L = len(s)
        in_quote = False
        result = []
        k = 0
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
        line = "".join(result)
        line = line.strip(" ")
        
        if line == "":
            continue
        
        if line.startswith("["):
            if not line.endswith("]"):
                errors.append(line_no)
                continue
            name = line[1:-1].strip(" ")
            if not NAME_RE.match(name):
                errors.append(line_no)
                continue
            ensure_section(name)
            current_section = name
            continue
        
        # field
        # find first '='
        eq_idx = line.find("=")
        if eq_idx == -1:
            errors.append(line_no)
            continue
        
        is_plus = False
        key_end = eq_idx
        if eq_idx > 0 and line[eq_idx-1] == '+':
            is_plus = True
            key_end = eq_idx - 1
        
        key = line[:key_end].strip(" ")
        if not NAME_RE.match(key):
            errors.append(line_no)
            continue
        key = key.lower()
        
        value_part = line[eq_idx+1:]
        
        # parse items
        items = []
        valid = True
        pos = 0
        vl = len(value_part)
        
        # split by commas not in quotes, then parse each item
        # We need to parse item by item since quotes matter
        idx = 0
        while idx <= vl:
            # find next comma not in quotes, starting from idx
            start = idx
            in_q = False
            end = None
            p = idx
            while p < vl:
                ch = value_part[p]
                if in_q:
                    if ch == '"':
                        in_q = False
                    p += 1
                else:
                    if ch == '"':
                        in_q = True
                        p += 1
                    elif ch == ',':
                        end = p
                        break
                    else:
                        p += 1
            if end is None:
                end = vl
                item_str = value_part[start:end]
                more = False
            else:
                item_str = value_part[start:end]
                more = True
            
            # process item_str
            stripped = item_str.strip(" ")
            if stripped == "":
                pass  # dropped, nothing
            else:
                if stripped.startswith('"'):
                    # must end with a quote
                    if len(stripped) < 2 or not stripped.endswith('"'):
                        valid = False
                        break
                    inner = stripped[1:-1]
                    # check: must not have lone quotes, only "" pairs allowed, 
                    # and inner must not end mid-quote - we need to validate properly
                    # Parse inner: scan for " which must be followed by another "
                    res_item = []
                    qi = 0
                    qlen = len(inner)
                    ok = True
                    while qi < qlen:
                        c2 = inner[qi]
                        if c2 == '"':
                            if qi + 1 < qlen and inner[qi+1] == '"':
                                res_item.append('"')
                                qi += 2
                            else:
                                ok = False
                                break
                        else:
                            res_item.append(c2)
                            qi += 1
                    if not ok:
                        valid = False
                        break
                    items.append("".join(res_item))
                else:
                    if '"' in stripped:
                        valid = False
                        break
                    items.append(stripped)
            
            if not more:
                break
            idx = end + 1
        
        if not valid:
            errors.append(line_no)
            continue
        
        # apply to section
        sec_keys = section_keys_order[current_section]
        sec_dict = sections_map[current_section]
        
        if is_plus:
            if len(items) == 0:
                pass
            else:
                if key in sec_dict:
                    sec_dict[key].extend(items)
                else:
                    sec_dict[key] = list(items)
                    sec_keys.append(key)
        else:
            if len(items) == 0:
                if key in sec_dict:
                    del sec_dict[key]
                    sec_keys.remove(key)
            else:
                if key in sec_dict:
                    sec_keys.remove(key)
                sec_dict[key] = list(items)
                sec_keys.append(key)
    
    errors = sorted(errors)
    
    out_sections = []
    for name in sections_order:
        keys = section_keys_order[name]
        if len(keys) == 0:
            continue
        fields = []
        for k in keys:
            fields.append({"key": k, "items": sections_map[name][k]})
        out_sections.append({"name": name, "fields": fields})
    
    return {"sections": out_sections, "errors": errors}
