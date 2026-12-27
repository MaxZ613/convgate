import re

def solve(data):
    text = data["text"]
    lines = text.split("\n") if text != "" else []
    
    # Join continued lines
    joined = []  # list of (line_no, content)
    i = 0
    n = len(lines)
    while i < n:
        start_no = i + 1
        cur = lines[i]
        i += 1
        while cur.endswith("\\") and i < n:
            cur = cur[:-1] + lines[i].lstrip(" ")
            i += 1
        else:
            if cur.endswith("\\") and i >= n:
                cur = cur[:-1]
        joined.append((start_no, cur))
    
    name_re = re.compile(r'^[A-Za-z0-9\-_.]+$')
    
    def strip_comment(s):
        # find # outside quotes, first char or after space
        result = []
        in_quote = False
        j = 0
        L = len(s)
        while j < L:
            c = s[j]
            if c == '"':
                in_quote = not in_quote
                result.append(c)
                j += 1
                continue
            if c == '#' and not in_quote:
                if j == 0 or s[j-1] == ' ':
                    return s[:j]
            result.append(c)
            j += 1
        return s
    
    def parse_items(value_str):
        # returns (items, ok)
        items = []
        j = 0
        L = len(value_str)
        while j <= L:
            # find next comma outside quotes starting at j
            start = j
            in_quote = False
            k = j
            comma_pos = None
            while k < L:
                c = value_str[k]
                if c == '"':
                    in_quote = not in_quote
                elif c == ',' and not in_quote:
                    comma_pos = k
                    break
                k += 1
            if comma_pos is None:
                piece = value_str[start:]
                j = L + 1
            else:
                piece = value_str[start:comma_pos]
                j = comma_pos + 1
            
            piece_stripped = piece.strip(" ")
            if piece_stripped.startswith('"'):
                # must end with " and parse quoted content with "" escaping
                if len(piece_stripped) < 2 or not piece_stripped.endswith('"'):
                    return None, False
                inner = piece_stripped[1:-1]
                # process "" -> " and single " not allowed
                res_chars = []
                m = 0
                ML = len(inner)
                while m < ML:
                    if inner[m] == '"':
                        if m + 1 < ML and inner[m+1] == '"':
                            res_chars.append('"')
                            m += 2
                        else:
                            return None, False
                    else:
                        res_chars.append(inner[m])
                        m += 1
                items.append("".join(res_chars))
            else:
                if '"' in piece_stripped:
                    return None, False
                if piece_stripped == "":
                    # dropped
                    pass
                else:
                    items.append(piece_stripped)
            
            if comma_pos is None:
                break
        return items, True
    
    sections_order = []  # list of names in order
    sections_data = {}  # name -> dict key-> (items, index in fields_order)
    sections_fields_order = {}  # name -> list of keys in order
    
    current_section = ""
    sections_order.append("")
    sections_data[""] = {}
    sections_fields_order[""] = []
    
    errors = []
    
    for line_no, content in joined:
        stripped_comment = strip_comment(content)
        stripped = stripped_comment.strip(" ")
        if stripped == "":
            continue
        
        if stripped.startswith("["):
            if not stripped.endswith("]"):
                errors.append(line_no)
                continue
            inner = stripped[1:-1].strip(" ")
            if not name_re.match(inner):
                errors.append(line_no)
                continue
            current_section = inner
            if inner not in sections_data:
                sections_order.append(inner)
                sections_data[inner] = {}
                sections_fields_order[inner] = []
            continue
        
        # field line
        eq_pos = None
        for idx, c in enumerate(stripped):
            if c == '=':
                eq_pos = idx
                break
        if eq_pos is None:
            errors.append(line_no)
            continue
        
        is_plus = False
        key_end = eq_pos
        if eq_pos > 0 and stripped[eq_pos-1] == '+':
            is_plus = True
            key_end = eq_pos - 1
        
        key_raw = stripped[:key_end].strip(" ")
        key = key_raw.lower()
        
        if not name_re.match(key):
            errors.append(line_no)
            continue
        
        value_str = stripped[eq_pos+1:]
        items, ok = parse_items(value_str)
        if not ok:
            errors.append(line_no)
            continue
        
        sec_dict = sections_data[current_section]
        sec_order = sections_fields_order[current_section]
        
        if not is_plus:
            if len(items) == 0:
                if key in sec_dict:
                    del sec_dict[key]
                    sec_order.remove(key)
            else:
                if key in sec_dict:
                    sec_order.remove(key)
                sec_dict[key] = items
                sec_order.append(key)
        else:
            if len(items) == 0:
                pass
            else:
                if key in sec_dict:
                    sec_dict[key] = sec_dict[key] + items
                else:
                    sec_dict[key] = items
                    sec_order.append(key)
    
    result_sections = []
    for name in sections_order:
        order = sections_fields_order[name]
        if not order:
            continue
        fields = []
        for k in order:
            fields.append({"key": k, "items": sections_data[name][k]})
        result_sections.append({"name": name, "fields": fields})
    
    errors.sort()
    
    return {"sections": result_sections, "errors": errors}
