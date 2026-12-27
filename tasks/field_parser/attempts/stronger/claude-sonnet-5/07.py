import re

def solve(data):
    text = data["text"]
    
    # Split into raw lines (text has no \r, lines separated by \n)
    if text == "":
        raw_lines = []
    else:
        raw_lines = text.split("\n")
    
    # Join continued lines
    # Each raw_lines[i] corresponds to physical line i+1
    joined = []  # list of (line_number, content)
    i = 0
    n = len(raw_lines)
    while i < n:
        start_num = i + 1
        cur = raw_lines[i]
        i += 1
        while cur.endswith("\\") and i < n:
            cur = cur[:-1] + raw_lines[i].lstrip(" ")
            i += 1
        if cur.endswith("\\"):
            # last line of file, just remove trailing backslash
            cur = cur[:-1]
        joined.append((start_num, cur))
    
    name_re = re.compile(r'^[A-Za-z0-9\-_.]+$')
    
    sections_order = []  # list of names in order
    sections_data = {}   # name -> {"fields_order": [keys], "fields": {key: items}}
    
    def get_section(name):
        if name not in sections_data:
            sections_order.append(name)
            sections_data[name] = {"order": [], "fields": {}}
        return sections_data[name]
    
    cur_section_name = ""
    get_section(cur_section_name)  # ensure empty section exists in map but maybe not output if empty
    
    errors = []
    
    for line_num, line in joined:
        # process comments and quotes
        # find # that starts comment: first char or after space, outside quotes
        in_quotes = False
        comment_pos = None
        for idx, ch in enumerate(line):
            if ch == '"':
                in_quotes = not in_quotes
            elif ch == '#' and not in_quotes:
                if idx == 0 or line[idx-1] == ' ':
                    comment_pos = idx
                    break
        if comment_pos is not None:
            line = line[:comment_pos]
        
        stripped = line.strip(" ")
        if stripped == "":
            continue
        
        if stripped.startswith("["):
            # header
            if not stripped.endswith("]"):
                errors.append(line_num)
                continue
            inner = stripped[1:-1].strip(" ")
            if not name_re.match(inner):
                errors.append(line_num)
                continue
            cur_section_name = inner
            get_section(cur_section_name)
            continue
        
        # field line
        # find first '=' outside quotes? The problem says "first = on the line"
        # but we need to consider quotes? Let's check: comments are removed already.
        # The key part is before first '='. Need to find first '=' in the line (not quote-aware per spec,
        # since spec doesn't mention quotes for finding '=', it's about the whole line)
        eq_idx = stripped.find("=")
        if eq_idx == -1:
            errors.append(line_num)
            continue
        
        key_part = stripped[:eq_idx]
        op = "="
        if key_part.endswith("+"):
            op = "+="
            key_part = key_part[:-1]
        
        key = key_part.strip(" ")
        if not name_re.match(key):
            errors.append(line_num)
            continue
        key = key.lower()
        
        value_part = stripped[eq_idx+1:]
        
        # parse items
        items = []
        valid = True
        pos = 0
        L = len(value_part)
        # split by commas, respecting quotes
        cur_items_raw = []
        buf_start = 0
        idx2 = 0
        in_q = False
        parts = []
        last = 0
        while idx2 < L:
            ch = value_part[idx2]
            if ch == '"':
                in_q = not in_q
            elif ch == ',' and not in_q:
                parts.append(value_part[last:idx2])
                last = idx2 + 1
            idx2 += 1
        parts.append(value_part[last:])
        
        for part in parts:
            p = part.strip(" ")
            if p == "":
                continue  # empty unquoted item, left out
            if p.startswith('"'):
                if not p.endswith('"') or len(p) < 2:
                    valid = False
                    break
                innerp = p[1:-1]
                # check quotes: must be properly escaped, no unescaped single quote allowed
                # replace "" with " but ensure no lone "
                result_chars = []
                j = 0
                ok = True
                while j < len(innerp):
                    if innerp[j] == '"':
                        if j + 1 < len(innerp) and innerp[j+1] == '"':
                            result_chars.append('"')
                            j += 2
                        else:
                            ok = False
                            break
                    else:
                        result_chars.append(innerp[j])
                        j += 1
                if not ok:
                    valid = False
                    break
                items.append("".join(result_chars))
            else:
                if '"' in p:
                    valid = False
                    break
                items.append(p)
        
        if not valid:
            errors.append(line_num)
            continue
        
        sec = get_section(cur_section_name)
        
        if op == "=":
            if len(items) == 0:
                if key in sec["fields"]:
                    sec["fields"].pop(key)
                    sec["order"].remove(key)
            else:
                if key in sec["fields"]:
                    sec["order"].remove(key)
                sec["fields"][key] = items
                sec["order"].append(key)
        else:  # +=
            if len(items) == 0:
                pass
            else:
                if key in sec["fields"]:
                    sec["fields"][key] = sec["fields"][key] + items
                else:
                    sec["fields"][key] = items
                    sec["order"].append(key)
    
    out_sections = []
    for name in sections_order:
        sec = sections_data[name]
        if len(sec["order"]) == 0:
            continue
        fields = []
        for k in sec["order"]:
            fields.append({"key": k, "items": sec["fields"][k]})
        out_sections.append({"name": name, "fields": fields})
    
    errors.sort()
    
    return {"sections": out_sections, "errors": errors}
