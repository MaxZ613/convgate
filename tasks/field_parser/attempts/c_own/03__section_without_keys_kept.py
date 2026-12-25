import re
import json

def solve(data):
    text = data["text"]
    
    # Split into lines
    lines = text.split('\n')
    
    # Join continuation lines (lines ending with backslash)
    joined_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        line_num = i + 1
        
        # Keep joining while line ends with backslash
        while i < len(lines) and lines[i].endswith('\\'):
            line = line[:-1]  # Remove the backslash
            i += 1
            if i < len(lines):
                # Remove leading spaces from next line and join
                next_line = lines[i].lstrip(' ')
                line = line + next_line
        
        joined_lines.append((line_num, line))
        i += 1
    
    # Process lines
    sections = {}  # name -> {keys in order}
    section_order = []  # Track order of first appearance
    errors = []
    current_section = ""
    
    if "" not in sections:
        sections[""] = {}
        section_order.append("")
    
    for line_num, line in joined_lines:
        # Remove comments and handle quoted text
        processed = remove_comments(line)
        processed = processed.strip()
        
        # Skip blank lines
        if not processed:
            continue
        
        # Check if section header
        if processed.startswith('['):
            if processed.endswith(']'):
                section_name = processed[1:-1].strip()
                if is_valid_name(section_name) and section_name:
                    current_section = section_name
                    if current_section not in sections:
                        sections[current_section] = {}
                        section_order.append(current_section)
                else:
                    errors.append(line_num)
            else:
                errors.append(line_num)
        else:
            # Field line
            if not parse_field(processed, sections, current_section):
                errors.append(line_num)
    
    # Build output
    result_sections = []
    for section_name in section_order:
        section_data = sections[section_name]
        if section_data:  # Only include non-empty sections
            fields = []
            for key in section_data["_order"]:
                fields.append({
                    "key": key,
                    "items": section_data[key]
                })
            result_sections.append({
                "name": section_name,
                "fields": fields
            })
    
    return {
        "sections": result_sections,
        "errors": sorted(errors)
    }

def remove_comments(line):
    """Remove comments while respecting quoted text"""
    result = []
    in_quotes = False
    i = 0
    while i < len(line):
        if line[i] == '"':
            in_quotes = not in_quotes
            result.append(line[i])
            i += 1
        elif not in_quotes and line[i] == '#':
            # Comment starts if it's first char or preceded by space
            if i == 0 or (i > 0 and line[i-1] == ' '):
                break
            else:
                result.append(line[i])
                i += 1
        else:
            result.append(line[i])
            i += 1
    
    return ''.join(result)

def is_valid_name(name):
    """Check if name contains only valid characters"""
    if not name:
        return False
    return all(c.isalnum() or c in '-_.' for c in name)

def parse_field(line, sections, current_section):
    """Parse a field line and return True if valid, False if error"""
    # Find the = or +=
    eq_pos = line.find('=')
    if eq_pos == -1:
        return False
    
    # Check for +=
    is_append = False
    key_end = eq_pos
    if eq_pos > 0 and line[eq_pos - 1] == '+':
        is_append = True
        key_end = eq_pos - 1
    
    key = line[:key_end].strip()
    if not is_valid_name(key):
        return False
    
    key = key.lower()
    
    # Parse items from value
    value_str = line[eq_pos + 1:]
    if any('"' in p and p.strip()[0] != '"' for p in re.findall(r'(?:[^",]|"[^"]*"?)+', value_str)):
        return False
    if any(p.strip()[:1] == '"' and p.count('"') % 2 == 0 and not re.fullmatch(r'"(?:[^"]|"")*"', p.strip()) for p in re.findall(r'(?:[^",]|"[^"]*"?)+', value_str)):
        return False
    if value_str.count('"') % 2:
        return False
    items = parse_items(value_str)
    items = items and [x.replace("\x01", "") for x in items]
    items = items and [x.replace("\x00", " ") for x in items]
    
    # Initialize section if needed
    if current_section not in sections:
        sections[current_section] = {"_order": []}
    
    if "_order" not in sections[current_section]:
        sections[current_section]["_order"] = []
    
    if is_append and not items:
        pass
    elif is_append:
        if key not in sections[current_section]:
            sections[current_section][key] = []
            sections[current_section]["_order"].append(key)
        sections[current_section][key].extend(items)
    else:
        if key not in sections[current_section]:
            sections[current_section]["_order"].append(key)
        
        if items:
            sections[current_section][key] = items
            if key in sections[current_section]["_order"]:
                sections[current_section]["_order"].remove(key)
                sections[current_section]["_order"].append(key)
        else:
            # Remove key if no items
            if key in sections[current_section]:
                del sections[current_section][key]
            if key in sections[current_section]["_order"]:
                sections[current_section]["_order"].remove(key)
    
    return True

def parse_items(value_str):
    """Parse comma-separated items, respecting quoted text"""
    items = []
    current = []
    in_quotes = False
    i = 0
    
    while i < len(value_str):
        if value_str[i] == '"':
            if in_quotes:
                # Check for double quote
                if i + 1 < len(value_str) and value_str[i + 1] == '"':
                    current.append('"')
                    i += 2
                    continue
                else:
                    in_quotes = False
                    i += 1
                    continue
            else:
                in_quotes = True
                current.append("\x01")
                i += 1
                continue
        elif value_str[i] == ',' and not in_quotes:
            item = ''.join(current).strip()
            if item or (len(current) > 0 and current[0] == '"'):
                items.append(item)
            current = []
            i += 1
        else:
            current.append(value_str[i].replace(" ", "\x00") if in_quotes else value_str[i])
            i += 1
    
    item = ''.join(current).strip()
    if item:
        items.append(item)
    
    return items
