def solve(data):
    text = data["text"]
    lines = text.split("\n")
    
    # Join continued lines (ending with backslash)
    joined_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        line_num = i + 1
        while line.endswith("\\") and i < len(lines) - 1:
            line = line[:-1] + lines[i + 1].lstrip(" ")
            i += 1
        if line.endswith("\\"):
            line = line[:-1]
        joined_lines.append((line, line_num))
        i += 1
    
    # Process lines
    errors = []
    sections = {}
    section_order = []
    current_section = ""
    
    sections[""] = {}
    section_order.append("")
    
    for line, line_num in joined_lines:
        # Remove comments and handle quotes
        processed = ""
        in_quote = False
        for i, ch in enumerate(line):
            if ch == '"':
                in_quote = not in_quote
                processed += ch
            elif ch == "#" and not in_quote:
                if i == 0 or line[i - 1] == " ":
                    break
                processed += ch
            else:
                processed += ch
        
        line = processed.strip()
        
        if not line:
            continue
        
        if line.startswith("["):
            if not line.endswith("]"):
                errors.append(line_num)
                continue
            section_name = line[1:-1].strip()
            if not is_valid_name(section_name):
                errors.append(line_num)
                continue
            current_section = section_name
            if current_section not in sections:
                sections[current_section] = {}
                section_order.append(current_section)
            continue
        
        if "=" not in line:
            errors.append(line_num)
            continue
        
        eq_idx = line.find("=")
        is_plus_eq = False
        if eq_idx > 0 and line[eq_idx - 1] == "+":
            is_plus_eq = True
            key = line[:eq_idx - 1].strip()
        else:
            key = line[:eq_idx].strip()
        
        if not key or not is_valid_name(key):
            errors.append(line_num)
            continue
        
        key = key.lower()
        value_str = line[eq_idx + 1:]
        
        import re
        if any(p.strip()[:1] == '"' and p.count('"') % 2 == 0 and not re.fullmatch(r'"(?:[^"]|"")*"', p.strip()) for p in re.findall(r'(?:[^",]|"[^"]*"?)+', value_str)):
            errors.append(line_num)
            continue
        items = parse_items(value_str)
        items = items and [x.replace("\x01", "") for x in items]
        items = items and [x.replace("\x00", " ") for x in items]
        if items is None:
            errors.append(line_num)
            continue
        
        if is_plus_eq:
            if key not in sections[current_section]:
                sections[current_section][key] = []
            sections[current_section][key].extend(items)
        else:
            if items:
                sections[current_section].pop(key, None)
                sections[current_section][key] = items
            else:
                sections[current_section].pop(key, None)
    
    result_sections = []
    for name in section_order:
        if sections[name]:
            fields = []
            for key in sections[name]:
                fields.append({"key": key, "items": sections[name][key]})
            result_sections.append({"name": name, "fields": fields})
    
    return {"sections": result_sections, "errors": sorted(errors)}


def is_valid_name(name):
    if not name:
        return False
    for c in name:
        if not (c.isalnum() or c in "-_."):
            return False
    return True


def parse_items(value_str):
    items = []
    current_item = ""
    in_quote = False
    i = 0
    
    while i < len(value_str):
        c = value_str[i]
        
        if in_quote:
            if c == '"':
                if i + 1 < len(value_str) and value_str[i + 1] == '"':
                    current_item += '"'
                    i += 2
                    continue
                else:
                    in_quote = False
                    i += 1
                    continue
            else:
                current_item += c.replace(" ", "\x00")
                i += 1
        else:
            if c == '"':
                if current_item.strip() != "":
                    return None
                in_quote = True
                current_item += "\x01"
                i += 1
            elif c == ",":
                stripped = current_item.strip()
                if stripped:
                    items.append(stripped)
                current_item = ""
                i += 1
            else:
                current_item += c
                i += 1
    
    if in_quote:
        return None
    
    stripped = current_item.strip()
    if stripped:
        items.append(stripped)
    
    return items
