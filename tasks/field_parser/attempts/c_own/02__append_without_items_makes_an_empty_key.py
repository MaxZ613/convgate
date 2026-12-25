import re
import json

def solve(data):
    text = data["text"]
    lines = text.split('\n')
    
    # Join lines ending with backslash
    joined_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        line_num = i + 1
        while line.endswith('\\') and i < len(lines) - 1:
            line = line[:-1] + lines[i + 1].lstrip(' ')
            i += 1
        # Remove trailing backslash from last line
        if line.endswith('\\'):
            line = line[:-1]
        joined_lines.append((line, line_num))
        i += 1
    
    # Process lines: handle comments, quotes, etc.
    sections = {}
    section_order = []
    current_section = ""
    errors = []
    
    for line_text, line_num in joined_lines:
        # Remove comments (outside quotes)
        processed = remove_comments(line_text)
        processed = processed.strip()
        
        if not processed:
            continue
        
        # Check if section header
        if processed.startswith('['):
            if not processed.endswith(']'):
                errors.append(line_num)
                continue
            section_name = processed[1:-1].strip()
            if not is_valid_name(section_name):
                errors.append(line_num)
                continue
            current_section = section_name
            if current_section not in sections:
                sections[current_section] = {}
                section_order.append(current_section)
            continue
        
        # It's a field line
        if '=' not in processed:
            errors.append(line_num)
            continue
        
        # Find the operator and key
        eq_pos = processed.find('=')
        is_append = False
        if eq_pos > 0 and processed[eq_pos - 1] == '+':
            is_append = True
            key = processed[:eq_pos - 1].strip()
        else:
            key = processed[:eq_pos].strip()
        
        if not is_valid_name(key):
            errors.append(line_num)
            continue
        
        key_lower = key.lower()
        value_part = processed[eq_pos + 1:]
        
        # Parse items
        try:
            if any('"' in p and p.strip()[0] != '"' for p in re.findall(r'(?:[^",]|"[^"]*"?)+', value_part)):
                raise ValueError
            if any(p.strip()[:1] == '"' and p.count('"') % 2 == 0 and not re.fullmatch(r'"(?:[^"]|"")*"', p.strip()) for p in re.findall(r'(?:[^",]|"[^"]*"?)+', value_part)):
                raise ValueError
            if value_part.count('"') % 2:
                raise ValueError
            items = parse_items(value_part)
            items = items and [x.replace("\x01", "") for x in items]
            items = items and [x.replace("\x00", " ") for x in items]
        except:
            errors.append(line_num)
            continue
        
        # Update section
        if current_section not in sections:
            sections[current_section] = {}
            section_order.append(current_section)
        
        if is_append:
            if key_lower in sections[current_section]:
                sections[current_section][key_lower].extend(items)
            else:
                sections[current_section][key_lower] = items
        else:
            if items:
                sections[current_section].pop(key_lower, None)
                sections[current_section][key_lower] = items
            else:
                sections[current_section].pop(key_lower, None)
    
    # Build output
    result_sections = []
    for sec_name in section_order:
        if sec_name in sections and sections[sec_name]:
            fields = []
            for key, items in sections[sec_name].items():
                fields.append({"key": key, "items": items})
            result_sections.append({"name": sec_name, "fields": fields})
    
    return {
        "sections": result_sections,
        "errors": sorted(errors)
    }

def remove_comments(line):
    result = []
    in_quotes = False
    i = 0
    while i < len(line):
        if line[i] == '"':
            in_quotes = not in_quotes
            result.append(line[i])
        elif line[i] == '#' and not in_quotes:
            if not result or result[-1] == ' ':
                break
            result.append(line[i])
        else:
            result.append(line[i])
        i += 1
    return ''.join(result)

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
            if in_quotes:
                if i + 1 < len(value_part) and value_part[i + 1] == '"':
                    current_item.append('"')
                    i += 2
                    continue
                else:
                    in_quotes = False
                    i += 1
                    continue
            else:
                in_quotes = True
                current_item.append("\x01")
                i += 1
                continue
        elif value_part[i] == ',' and not in_quotes:
            item_str = ''.join(current_item).strip()
            if item_str or any(c == '"' for c in ''.join(current_item)):
                items.append(item_str)
            current_item = []
            i += 1
        else:
            current_item.append(value_part[i].replace(" ", "\x00") if in_quotes else value_part[i])
            i += 1
    
    item_str = ''.join(current_item).strip()
    if item_str or any(c == '"' for c in ''.join(current_item)):
        items.append(item_str)
    
    return items
