import json
import re

def solve(data):
    text = data["text"]
    lines = text.split('\n')
    
    # Join lines ending with backslash
    joined_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        line_num = i + 1
        while i < len(lines) and lines[i].endswith('\\'):
            line = line[:-1]  # Remove trailing backslash
            i += 1
            if i < len(lines):
                # Remove leading spaces from next line
                next_line = lines[i].lstrip(' ')
                line += next_line
        joined_lines.append((line, line_num))
        i += 1
    
    # Process lines
    errors = []
    sections = {}  # name -> {keys: {key -> items}}
    section_order = []
    current_section = ""
    
    if "" not in sections:
        sections[""] = {}
        section_order.append("")
    
    for line, line_num in joined_lines:
        # Remove comments and handle quotes
        processed = remove_comments(line)
        processed = processed.strip()
        
        # Skip blank lines
        if not processed:
            continue
        
        # Check for section header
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
        
        # Process as field
        if '=' not in processed:
            errors.append(line_num)
            continue
        
        # Find the operator (= or +=)
        eq_pos = processed.find('=')
        operator = '='
        key_part = processed[:eq_pos]
        
        if key_part.endswith('+'):
            operator = '+='
            key_part = key_part[:-1]
        
        key = key_part.strip()
        if not is_valid_name(key):
            errors.append(line_num)
            continue
        
        key = key.lower()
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
            items = items and [x.replace("\x00", " ") for x in items]
        except:
            errors.append(line_num)
            continue
        
        # Update section
        if current_section not in sections:
            sections[current_section] = {}
        
        if operator == '=':
            if items:
                sections[current_section][key] = items
            elif key in sections[current_section]:
                del sections[current_section][key]
        else:  # +=
            if items:
                if key not in sections[current_section]:
                    sections[current_section][key] = []
                sections[current_section][key].extend(items)
    
    # Build output
    result_sections = []
    for section_name in section_order:
        if section_name in sections and sections[section_name]:
            fields = []
            # Maintain order of keys as they appear
            for key in sections[section_name]:
                fields.append({
                    "key": key,
                    "items": sections[section_name][key]
                })
            result_sections.append({
                "name": section_name,
                "fields": fields
            })
    
    return {
        "sections": result_sections,
        "errors": sorted(errors)
    }

def is_valid_name(name):
    if not name:
        return False
    return all(c.isalnum() or c in '-_.' for c in name)

def remove_comments(line):
    result = []
    in_quotes = False
    i = 0
    while i < len(line):
        if line[i] == '"':
            in_quotes = not in_quotes
            result.append(line[i])
        elif line[i] == '#' and not in_quotes:
            if i == 0 or (i > 0 and line[i-1] == ' '):
                break
            result.append(line[i])
        else:
            result.append(line[i])
        i += 1
    return ''.join(result)

def parse_items(value_part):
    items = []
    current = []
    in_quotes = False
    i = 0
    
    while i < len(value_part):
        if value_part[i] == '"':
            if in_quotes:
                if i + 1 < len(value_part) and value_part[i + 1] == '"':
                    current.append('"')
                    i += 2
                    continue
                else:
                    in_quotes = False
                    i += 1
                    continue
            else:
                in_quotes = True
                i += 1
                continue
        elif value_part[i] == ',' and not in_quotes:
            item = ''.join(current).strip()
            if item or (i > 0 and value_part[:i].rstrip()[-1:] == '"'):
                items.append(item)
            current = []
            i += 1
        else:
            current.append(value_part[i].replace(" ", "\x00") if in_quotes else value_part[i])
            i += 1
    
    item = ''.join(current).strip()
    if item or (len(value_part) > 0 and value_part[-1] == '"'):
        items.append(item)
    
    return [item for item in items if item or item == ""]
