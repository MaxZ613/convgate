import re
import json

def solve(data):
    text = data["text"]
    
    if not text:
        return {"sections": [], "errors": []}
    
    lines = text.split('\n')
    
    # Step 1: Join lines ending with backslash
    joined_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        line_num = i + 1
        
        while i < len(lines) and lines[i].endswith('\\'):
            line = line[:-1]  # Remove backslash
            if i + 1 < len(lines):
                next_line = lines[i + 1]
                # Remove leading spaces from next line
                next_line = next_line.lstrip(' ')
                line += next_line
            i += 1
        
        joined_lines.append((line_num, line))
        i += 1
    
    # Step 2: Process each line
    sections = {}  # name -> {key -> [items]}
    section_order = []
    errors = []
    current_section = ""
    
    for line_num, line in joined_lines:
        # Remove comments and handle quotes
        in_quote = False
        processed = []
        i = 0
        while i < len(line):
            if line[i] == '"':
                in_quote = not in_quote
                processed.append(line[i])
            elif line[i] == '#' and not in_quote:
                if not processed or processed[-1] == ' ':
                    break
                processed.append(line[i])
            else:
                processed.append(line[i])
            i += 1
        
        line = ''.join(processed).strip()
        
        if not line:
            continue
        
        # Check if section header
        if line.startswith('['):
            if not line.endswith(']'):
                errors.append(line_num)
                continue
            
            section_name = line[1:-1].strip()
            
            # Validate section name
            if not section_name or not re.match(r'^[a-zA-Z0-9\-_.]+$', section_name):
                errors.append(line_num)
                continue
            
            current_section = section_name
            if section_name not in sections:
                sections[section_name] = {}
                section_order.append(section_name)
            continue
        
        # Must be a field
        # Ensure current section exists
        if current_section not in sections:
            sections[current_section] = {}
            section_order.insert(0, current_section)
        
        # Find the = or +=
        eq_pos = line.find('=')
        if eq_pos == -1:
            errors.append(line_num)
            continue
        
        is_append = False
        key_part = line[:eq_pos]
        if key_part.endswith('+'):
            is_append = True
            key_part = key_part[:-1]
        
        key = key_part.strip().lower()
        
        # Validate key
        if not key or not re.match(r'^[a-zA-Z0-9\-_.]+$', key):
            errors.append(line_num)
            continue
        
        value_part = line[eq_pos + 1:]
        
        if any('"' in p and p.strip()[0] != '"' for p in re.findall(r'(?:[^",]|"[^"]*"?)+', value_part)):
            errors.append(line_num)
            continue
        if any(p.strip()[:1] == '"' and p.count('"') % 2 == 0 and not re.fullmatch(r'"(?:[^"]|"")*"', p.strip()) for p in re.findall(r'(?:[^",]|"[^"]*"?)+', value_part)):
            errors.append(line_num)
            continue
        if value_part.count('"') % 2:
            errors.append(line_num)
            continue
        # Parse items (comma-separated, handling quotes)
        items = []
        current_item = []
        i = 0
        in_quote = False
        
        while i < len(value_part):
            if value_part[i] == '"':
                if in_quote:
                    if i + 1 < len(value_part) and value_part[i + 1] == '"':
                        current_item.append('"')
                        i += 2
                        continue
                    else:
                        in_quote = False
                else:
                    in_quote = True
                    current_item.append("\x01")
                i += 1
            elif value_part[i] == ',' and not in_quote:
                item_str = ''.join(current_item).strip()
                if item_str or current_item and current_item[0] == '"':
                    items.append(item_str)
                current_item = []
                i += 1
            else:
                current_item.append(value_part[i].replace(" ", "\x00") if in_quote else value_part[i])
                i += 1
        
        item_str = ''.join(current_item).strip()
        if item_str or current_item and current_item[0] == '"':
            items.append(item_str)
        
        # Process quoted items
        items = items and [x.replace("\x01", "") for x in items]
        items = items and [x.replace("\x00", " ") for x in items]
        processed_items = []
        for item in items:
            if item.startswith('"') and item.endswith('"'):
                processed_items.append(item[1:-1])
            elif '"' in item:
                errors.append(line_num)
                break
            else:
                processed_items.append(item)
        else:
            # No error in items
            if is_append and not items:
                pass
            elif is_append:
                if key not in sections[current_section]:
                    sections[current_section][key] = []
                sections[current_section][key].extend(processed_items)
            else:
                if processed_items or any(it.startswith('"') for it in items):
                    sections[current_section].pop(key, None)
                    sections[current_section][key] = processed_items
                elif key in sections[current_section]:
                    del sections[current_section][key]
            continue
    
    # Build output
    result_sections = []
    for section_name in section_order:
        if sections[section_name]:
            fields = []
            for key in sections[section_name]:
                fields.append({"key": key, "items": sections[section_name][key]})
            result_sections.append({"name": section_name, "fields": fields})
    
    return {
        "sections": result_sections,
        "errors": sorted(errors)
    }
