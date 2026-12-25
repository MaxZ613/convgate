def solve(data):
    text = data["text"]
    lines = text.split("\n")
    
    # Join lines that end with backslash
    joined_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        line_num = i + 1
        while line.endswith("\\") and i < len(lines) - 1:
            line = line[:-1] + lines[i + 1].lstrip()
            i += 1
        # Remove trailing backslash from last line
        if line.endswith("\\"):
            line = line[:-1]
        joined_lines.append((line_num, line))
        i += 1
    
    # Parse sections and fields
    sections = {}  # {section_name: {key: [items]}}
    section_order = []  # Track order of first appearance
    errors = []
    current_section = ""
    
    # Ensure empty section exists
    sections[""] = {}
    section_order.append("")
    
    for line_num, line in joined_lines:
        # Remove comments
        in_quote = False
        comment_pos = -1
        for i, ch in enumerate(line):
            if ch == '"':
                in_quote = not in_quote
            elif ch == "#" and not in_quote and (i == 0 or line[i-1] == " "):
                comment_pos = i
                break
        
        if comment_pos >= 0:
            line = line[:comment_pos]
        
        # Strip leading/trailing spaces
        line = line.strip()
        
        # Skip blank lines
        if not line:
            continue
        
        # Check for section header
        if line.startswith("["):
            if line.endswith("]"):
                section_name = line[1:-1].strip()
                if is_valid_name(section_name):
                    current_section = section_name
                    if section_name not in sections:
                        sections[section_name] = {}
                        section_order.append(section_name)
                else:
                    errors.append(line_num)
            else:
                errors.append(line_num)
            continue
        
        # Parse field
        # Find the = or +=
        eq_pos = line.find("=")
        if eq_pos == -1:
            errors.append(line_num)
            continue
        
        is_append = False
        key_end = eq_pos
        if eq_pos > 0 and line[eq_pos - 1] == "+":
            is_append = True
            key_end = eq_pos - 1
        
        key = line[:key_end].strip().lower()
        
        if not is_valid_name(key):
            errors.append(line_num)
            continue
        
        # Parse value (items)
        value_str = line[eq_pos + 1:]
        import re
        if any('"' in p and p.strip()[0] != '"' for p in re.findall(r'(?:[^",]|"[^"]*"?)+', value_str)):
            errors.append(line_num)
            continue
        import re
        if any(p.strip()[:1] == '"' and p.count('"') % 2 == 0 and not re.fullmatch(r'"(?:[^"]|"")*"', p.strip()) for p in re.findall(r'(?:[^",]|"[^"]*"?)+', value_str)):
            errors.append(line_num)
            continue
        import re
        if value_str.count('"') % 2:
            errors.append(line_num)
            continue
        items = parse_items(value_str)
        items = items and [x.replace("\x01", "") for x in items]
        items = items and [x.replace("\x00", " ") for x in items]
        
        # Update section
        if is_append:
            if key not in sections[current_section]:
                sections[current_section][key] = []
            sections[current_section][key].extend(items)
        else:
            if items:
                sections[current_section].pop(key, None)
            if items or key in sections[current_section]:
                sections[current_section][key] = items
                if not items:
                    del sections[current_section][key]
    
    # Build output
    result_sections = []
    for section_name in section_order:
        section_dict = sections[section_name]
        if not section_dict:
            continue
        
        fields = []
        for key, items in section_dict.items():
            fields.append({"key": key, "items": items})
        
        result_sections.append({"name": section_name, "fields": fields})
    
    return {"sections": result_sections, "errors": sorted(errors)}


def is_valid_name(name):
    if not name:
        return False
    for ch in name:
        if not (ch.isalnum() or ch in "-_."):
            return False
    return True


def parse_items(value_str):
    items = []
    current_item = []
    in_quote = False
    i = 0
    
    while i < len(value_str):
        ch = value_str[i]
        
        if in_quote:
            if ch == '"':
                if i + 1 < len(value_str) and value_str[i + 1] == '"':
                    current_item.append('"')
                    i += 2
                    continue
                else:
                    in_quote = False
                    i += 1
                    continue
            else:
                current_item.append(ch.replace(" ", "\x00"))
                i += 1
        else:
            if ch == '"':
                in_quote = True
                current_item.append("\x01")
                i += 1
            elif ch == ",":
                item_str = "".join(current_item).strip()
                if item_str or current_item and current_item[0] == "":
                    items.append(item_str)
                current_item = []
                i += 1
            else:
                current_item.append(ch)
                i += 1
    
    item_str = "".join(current_item).strip()
    if item_str or (current_item and len(current_item) > 0 and "".join(current_item).strip() == ""):
        items.append(item_str)
    
    return [item for item in items if item or item == ""]
