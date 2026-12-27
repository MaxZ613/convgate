import json
import re

def solve(data):
    text = data["text"]
    
    if text == "":
        lines = []
    else:
        lines = text.split("\n")
    
    # Step 1: join continued lines, track starting line number (1-indexed)
    joined = []  # list of (start_line_no, content)
    i = 0
    n = len(lines)
    while i < n:
        start = i
        cur = lines[i]
        while cur.endswith("\\"):
            cur = cur[:-1]
            i += 1
            if i < n:
                nxt = lines[i]
                # remove leading spaces of next line
                nxt_stripped = nxt.lstrip(" ")
                cur = cur + nxt_stripped
            else:
                break
        joined.append((start + 1, cur))
        i += 1
    
    name_re = re.compile(r'^[A-Za-z0-9_.\-]+$')
    
    sections_order = []  # list of names in order first encountered
    sections_data = {}  # name -> dict key -> items (list), also need field order
    sections_field_order = {}  # name -> list of keys in order
    
    errors = []
    
    current_section = ""
    # ensure empty section exists conceptually
    sections_data[""] = {}
    sections_field_order[""] = []
    sections_order.append("")
    
    for line_no, raw in joined:
        # process comments considering quotes
        result_chars = []
        in_quote = False
        j = 0
        L = len(raw)
        comment_start = None
        while j < L:
            c = raw[j]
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
                    if j == 0 or raw[j-1] == ' ':
                        comment_start = j
                        break
                    else:
                        result_chars.append(c)
                        j += 1
                else:
                    result_chars.append(c)
                    j += 1
        
        line_content = "".join(result_chars)
        stripped = line_content.strip(" ")
        
        if stripped == "":
            continue
        
        # Header?
        if stripped.startswith("["):
            if not stripped.endswith("]"):
                errors.append(line_no)
                continue
            name = stripped[1:-1].strip(" ")
            if not name_re.match(name):
                errors.append(line_no)
                continue
            # valid header
            current_section = name
            if name not in sections_data:
                sections_data[name] = {}
                sections_field_order[name] = []
                sections_order.append(name)
            continue
        
        # Field: find first '='
        eq_idx = stripped.find("=")
        if eq_idx == -1:
            errors.append(line_no)
            continue
        
        key_part = stripped[:eq_idx]
        is_append = False
        if key_part.endswith("+"):
            is_append = True
            key_part = key_part[:-1]
        
        key = key_part.strip(" ")
        key_lower = key.lower()
        
        if not name_re.match(key_lower):
            errors.append(line_no)
            continue
        
        value_part = stripped[eq_idx+1:]
        
        # parse items from value_part
        items = []
        valid = True
        k = 0
        VL = len(value_part)
        
        while k < VL:
            # skip leading spaces handled by strip later, but need to find item boundaries
            # find next comma that's not inside quotes
            # parse one item
            # first, let's find the item text up to next unquoted comma
            item_start = k
            in_q = False
            item_end = None
            idx = k
            while idx < VL:
                c = value_part[idx]
                if in_q:
                    if c == '"':
                        in_q = False
                    idx += 1
                else:
                    if c == '"':
                        in_q = True
                        idx += 1
                    elif c == ',':
                        item_end = idx
                        break
                    else:
                        idx += 1
            if item_end is None:
                item_text = value_part[item_start:]
                k = VL
            else:
                item_text = value_part[item_start:item_end]
                k = item_end + 1
            
            item_text_stripped = item_text.strip(" ")
            
            if item_text_stripped == "":
                continue
            
            if item_text_stripped.startswith('"'):
                if not item_text_stripped.endswith('"') or len(item_text_stripped) < 2:
                    valid = False
                    break
                inner = item_text_stripped[1:-1]
                # check for lone quotes - single " not allowed, must be doubled
                # process inner: replace "" with ", disallow single "
                res = []
                p = 0
                IL = len(inner)
                bad = False
                while p < IL:
                    if inner[p] == '"':
                        if p+1 < IL and inner[p+1] == '"':
                            res.append('"')
                            p += 2
                        else:
                            bad = True
                            break
                    else:
                        res.append(inner[p])
                        p += 1
                if bad:
                    valid = False
                    break
                items.append("".join(res))
            else:
                if '"' in item_text_stripped:
                    valid = False
                    break
                items.append(item_text_stripped)
        
        if not valid:
            errors.append(line_no)
            continue
        
        sec = sections_data[current_section]
        order = sections_field_order[current_section]
        
        if is_append:
            if len(items) == 0:
                pass  # no change
            else:
                if key_lower in sec:
                    sec[key_lower].extend(items)
                else:
                    sec[key_lower] = list(items)
                    order.append(key_lower)
        else:
            if len(items) == 0:
                if key_lower in sec:
                    del sec[key_lower]
                    order.remove(key_lower)
            else:
                if key_lower in sec:
                    order.remove(key_lower)
                sec[key_lower] = list(items)
                order.append(key_lower)
    
    out_sections = []
    for name in sections_order:
        order = sections_field_order[name]
        if len(order) == 0:
            continue
        sec = sections_data[name]
        fields = [{"key": k, "items": sec[k]} for k in order]
        out_sections.append({"name": name, "fields": fields})
    
    errors.sort()
    
    return {"sections": out_sections, "errors": errors}
