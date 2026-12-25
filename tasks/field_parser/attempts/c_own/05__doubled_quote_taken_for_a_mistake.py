import re
import json

def solve(data):
    text = data["text"]
    
    # Step 1: Join lines ending with backslash
    lines = text.split('\n')
    joined_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        original_line_num = i + 1
        while i < len(lines) and lines[i].endswith('\\'):
            line = line[:-1]  # Remove trailing backslash
            i += 1
            if i < len(lines):
                # Remove leading spaces from next line
                next_line = lines[i].lstrip(' ')
                line += next_line
        joined_lines.append((line, original_line_num))
        i += 1
    
    # Step 2: Process lines (comments, sections, fields)
    sections_dict = {}  # name -> {'fields': {key -> items}, 'order': [keys]}
    sections_order = []  # Track order of section names
    current_section = ""
    errors = []
    
    for line_text, line_num in joined_lines:
        # Remove comments
        in_quotes = False
        processed = []
        i = 0
        while i < len(line_text):
            if line_text[i] == '"':
                in_quotes = not in_quotes
                processed.append(line_text[i])
            elif line_text[i] == '#' and not in_quotes:
                if i == 0 or (i > 0 and line_text[i-1] == ' '):
                    break
                processed.append(line_text[i])
            else:
                processed.append(line_text[i])
            i += 1
        
        line_text = ''.join(processed).strip()
        
        # Skip blank lines
        if not line_text:
            continue
        
        # Check for section header
        if line_text.startswith('['):
            if line_text.endswith(']'):
                section_name = line_text[1:-1].strip()
                if is_valid_name(section_name):
                    current_section = section_name
                    if current_section not in sections_dict:
                        sections_dict[current_section] = {'fields': {}, 'order': []}
                        sections_order.append(current_section)
                else:
                    errors.append(line_num)
            else:
                errors.append(line_num)
        else:
            # Field line
            result = parse_field(line_text)
            if result is None:
                errors.append(line_num)
            else:
                key, operator, items = result
                if not is_valid_name(key):
                    errors.append(line_num)
                else:
                    key_lower = key.lower()
                    if current_section not in sections_dict:
                        sections_dict[current_section] = {'fields': {}, 'order': []}
                        sections_order.append(current_section)
                    
                    section = sections_dict[current_section]
                    if operator == '=':
                        if items:
                            section['fields'][key_lower] = items
                            if key_lower not in section['order']:
                                section['order'].append(key_lower)
                            else:
                                # Move to end
                                section['order'].remove(key_lower)
                                section['order'].append(key_lower)
                        else:
                            if key_lower in section['fields']:
                                del section['fields'][key_lower]
                                section['order'].remove(key_lower)
                    else:  # +=
                        if items:
                            if key_lower not in section['fields']:
                                section['fields'][key_lower] = items
                                section['order'].append(key_lower)
                            else:
                                section['fields'][key_lower].extend(items)
    
    # Step 3: Build output
    output_sections = []
    for section_name in sections_order:
        section = sections_dict[section_name]
        if section['fields']:
            fields = []
            for key in section['order']:
                if key in section['fields']:
                    fields.append({
                        "key": key,
                        "items": section['fields'][key]
                    })
            output_sections.append({
                "name": section_name,
                "fields": fields
            })
    
    return {
        "sections": output_sections,
        "errors": sorted(errors)
    }

def is_valid_name(name):
    if not name:
        return False
    return bool(re.match(r'^[a-zA-Z0-9\-_.]+$', name))

def parse_field(line):
    # Find the = or += operator
    eq_pos = line.find('=')
    if eq_pos == -1:
        return None
    
    operator = '='
    key_end = eq_pos
    if eq_pos > 0 and line[eq_pos - 1] == '+':
        operator = '+='
        key_end = eq_pos - 1
    
    key = line[:key_end].strip()
    value_str = line[eq_pos + 1:]
    
    # Parse items
    if any(p.strip()[:1] == '"' and p.count('"') % 2 == 0 and not re.fullmatch(r'"(?:[^"]|"")*"', p.strip()) for p in re.findall(r'(?:[^",]|"[^"]*"?)+', value_str)):
        return None
    items = parse_items(value_str)
    items = items and [x.replace("\x01", "") for x in items]
    items = items and [x.replace("\x00", " ") for x in items]
    if items is None:
        return None
    
    return (key, operator, items)

def parse_items(value_str):
    items = []
    current_item = []
    in_quotes = False
    i = 0
    
    while i < len(value_str):
        if value_str[i] == '"':
            if not in_quotes and not ''.join(current_item).strip():
                # Start of quoted item
                in_quotes = True
                i += 1
                while i < len(value_str):
                    if value_str[i] == '"':
                        if i + 1 < len(value_str) and value_str[i + 1] == '"':
                            current_item.append('"')
                            i += 2
                        else:
                            in_quotes = False
                            current_item.append("\x01")
                            i += 1
                            break
                    else:
                        current_item.append(value_str[i].replace(" ", "\x00"))
                        i += 1
                if in_quotes:
                    return None
            else:
                return None
        elif value_str[i] == ',' and not in_quotes:
            item_str = ''.join(current_item).strip()
            if item_str:
                items.append(item_str)
            current_item = []
            i += 1
        else:
            current_item.append(value_str[i])
            i += 1
    
    item_str = ''.join(current_item).strip()
    if item_str or (current_item and any(c == '"' for c in ''.join(current_item))):
        if '"' in ''.join(current_item) and not (current_item and current_item[0] == '"'):
            return None
        items.append(item_str)
    
    return items
