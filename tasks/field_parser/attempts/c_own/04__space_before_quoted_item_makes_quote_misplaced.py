import json
import re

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
        
        while line.endswith('\\'):
            line = line[:-1]  # Remove trailing backslash
            i += 1
            if i < len(lines):
                next_line = lines[i]
                # Remove leading spaces from next line
                next_line = next_line.lstrip(' ')
                line += next_line
            else:
                break
        
        joined_lines.append((line_num, line))
        i += 1
    
    # Step 2: Process lines (comments, quotes, etc.)
    sections = {}  # name -> {keys in order}
    section_order = []
    current_section = ""
    errors = []
    
    for line_num, line in joined_lines:
        # Remove comments
        in_quotes = False
        processed = []
        i = 0
        while i < len(line):
            if line[i] == '"':
                in_quotes = not in_quotes
                processed.append(line[i])
            elif line[i] == '#' and not in_quotes:
                if i == 0 or (i > 0 and line[i-1] == ' '):
                    # Start of comment
                    break
                else:
                    processed.append(line[i])
            else:
                processed.append(line[i])
            i += 1
        
        line = ''.join(processed)
        
        # Strip leading/trailing spaces
        line = line.strip()
        
        # Skip blank lines
        if not line:
            continue
        
        # Check for section header
        if line.startswith('['):
            if line.endswith(']'):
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
        if '=' not in line:
            errors.append(line_num)
            continue
        
        # Find the = or +=
        eq_pos = line.find('=')
        if eq_pos == -1:
            errors.append(line_num)
            continue
        
        is_append = False
        if eq_pos > 0 and line[eq_pos - 1] == '+':
            is_append = True
            key_part = line[:eq_pos - 1]
        else:
            key_part = line[:eq_pos]
        
        key = key_part.strip().lower()
        
        if not is_valid_name(key):
            errors.append(line_num)
            continue
        
        value_part = line[eq_pos + 1:]
        if any(p.strip()[:1] == '"' and p.count('"') % 2 == 0 and not re.fullmatch(r'"(?:[^"]|"")*"', p.strip()) for p in re.findall(r'(?:[^",]|"[^"]*"?)+', value_part)):
            errors.append(line_num)
            continue
        try:
            items = parse_items(value_part)
        except ValueError:
            errors.append(line_num)
            continue
        
        if current_section not in sections:
            sections[current_section] = {}
            if current_section not in section_order:
                section_order.append(current_section)
        
        if is_append and not items:
            pass
        elif is_append:
            if key in sections[current_section]:
                sections[current_section][key].extend(items)
            else:
                sections[current_section][key] = items
        else:
            if items:
                sections[current_section].pop(key, None)
                sections[current_section][key] = items
            else:
                if key in sections[current_section]:
                    del sections[current_section][key]
    
    # Build output
    result_sections = []
    for section_name in section_order:
        if section_name in sections and sections[section_name]:
            fields = []
            for key, items in sections[section_name].items():
                fields.append({"key": key, "items": items})
            result_sections.append({"name": section_name, "fields": fields})
    
    return {
        "sections": result_sections,
        "errors": sorted(errors)
    }

def is_valid_name(name):
    if not name:
        return False
    return all(c.isalnum() or c in '-_.' for c in name)

def parse_items(value_part):
    items = []
    current_item = []
    in_quotes = False
    i = 0
    
    while i < len(value_part):
        if value_part[i] == '"':
            if not in_quotes and not current_item:
                in_quotes = True
                i += 1
            elif in_quotes:
                if i + 1 < len(value_part) and value_part[i + 1] == '"':
                    current_item.append('"')
                    i += 2
                else:
                    in_quotes = False
                    i += 1
            else:
                raise ValueError  # Error: quote in unquoted item
        elif value_part[i] == ',' and not in_quotes:
            item_str = ''.join(current_item).strip()
            if item_str or current_item and current_item[0] == '':  # Preserve ""
                items.append(item_str)
            current_item = []
            i += 1
        else:
            current_item.append(value_part[i])
            i += 1
    
    if in_quotes:
        raise ValueError  # Error: unclosed quote
    
    item_str = ''.join(current_item).strip()
    if item_str or (current_item and len(current_item) == 0 and any(c == '"' for c in value_part)):
        items.append(item_str)
    
    # Re-parse to handle empty quoted strings
    return parse_items_v2(value_part)

def parse_items_v2(value_part):
    items = []
    i = 0
    
    while i < len(value_part):
        # Skip leading spaces
        while i < len(value_part) and value_part[i] == ' ':
            i += 1
        
        if i >= len(value_part):
            break
        
        if value_part[i] == '"':
            # Quoted item
            i += 1
            item = []
            while i < len(value_part):
                if value_part[i] == '"':
                    if i + 1 < len(value_part) and value_part[i + 1] == '"':
                        item.append('"')
                        i += 2
                    else:
                        i += 1
                        break
                else:
                    item.append(value_part[i])
                    i += 1
            items.append(''.join(item))
        else:
            # Unquoted item
            item = []
            while i < len(value_part) and value_part[i] != ',':
                item.append(value_part[i])
                i += 1
            item_str = ''.join(item).strip()
            if item_str:
                items.append(item_str)
        
        # Skip to next comma
        while i < len(value_part) and value_part[i] == ' ':
            i += 1
        if i < len(value_part) and value_part[i] == ',':
            i += 1
    
    return items
