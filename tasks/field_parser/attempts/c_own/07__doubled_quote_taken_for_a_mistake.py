import json
import re

def solve(data):
    text = data["text"]
    lines = text.split('\n')
    
    # Step 1: Join continued lines
    joined_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        line_num = i + 1
        
        while line.endswith('\\') and i < len(lines) - 1:
            line = line[:-1]  # Remove the backslash
            i += 1
            next_line = lines[i]
            # Remove spaces at the start of the next line
            next_line = next_line.lstrip(' ')
            line += next_line
        
        # Handle backslash at end of last line
        if line.endswith('\\'):
            line = line[:-1]
        
        joined_lines.append((line_num, line))
        i += 1
    
    # Step 2: Process lines
    sections = {}  # {section_name: {key: [items]}}
    section_order = []  # Track order of first appearance
    errors = []
    current_section = ""
    
    if "" not in sections:
        sections[""] = {}
        section_order.append("")
    
    for line_num, line in joined_lines:
        # Remove comments and handle quotes
        processed = remove_comments(line)
        processed = processed.strip()
        
        if not processed:  # Blank line
            continue
        
        if processed.startswith('['):  # Section header
            if not processed.endswith(']'):
                errors.append(line_num)
                continue
            
            section_name = processed[1:-1].strip()
            
            # Validate section name
            if not section_name or not is_valid_name(section_name):
                errors.append(line_num)
                continue
            
            current_section = section_name
            if current_section not in sections:
                sections[current_section] = {}
                section_order.append(current_section)
        else:  # Field line
            result = parse_field(processed)
            if result is None:
                errors.append(line_num)
                continue
            
            key, is_append, items = result
            
            # Validate key
            if not key or not is_valid_name(key):
                errors.append(line_num)
                continue
            
            key = key.lower()
            
            if current_section not in sections:
                sections[current_section] = {}
                section_order.append(current_section)
            
            if is_append and not items:
                pass
            elif is_append:
                if key not in sections[current_section]:
                    sections[current_section][key] = []
                if items:
                    sections[current_section][key].extend(items)
            else:
                if items:
                    sections[current_section].pop(key, None)
                    sections[current_section][key] = items
                else:
                    if key in sections[current_section]:
                        del sections[current_section][key]
    
    # Step 3: Build output
    result_sections = []
    for section_name in section_order:
        if section_name in sections and sections[section_name]:
            fields = []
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

def remove_comments(line):
    """Remove comments and handle quoted text."""
    result = []
    i = 0
    in_quotes = False
    
    while i < len(line):
        if line[i] == '"':
            in_quotes = not in_quotes
            result.append(line[i])
            i += 1
        elif line[i] == '#' and not in_quotes:
            if not result or (result and result[-1] == ' '):
                # Comment starts
                break
            else:
                result.append(line[i])
                i += 1
        else:
            result.append(line[i])
            i += 1
    
    return ''.join(result)

def parse_field(line):
    """Parse a field line. Returns (key, is_append, items) or None if error."""
    # Find the = or +=
    eq_pos = line.find('=')
    if eq_pos == -1:
        return None
    
    is_append = False
    if eq_pos > 0 and line[eq_pos - 1] == '+':
        is_append = True
        key = line[:eq_pos - 1].strip()
    else:
        key = line[:eq_pos].strip()
    
    value_part = line[eq_pos + 1:]
    
    # Parse items from value_part
    items = parse_items(value_part)
    if items is None:
        return None
    
    return (key, is_append, items)

def parse_items(value_str):
    """Parse comma-separated items, handling quotes. Returns list or None if error."""
    items = []
    current_item = []
    i = 0
    in_quotes = False
    
    while i < len(value_str):
        if value_str[i] == '"':
            if not in_quotes and current_item and not all(c == ' ' for c in current_item):
                # Quote starts but we have non-space content before it
                return None
            
            in_quotes = not in_quotes
            current_item.append(value_str[i])
            i += 1
        elif value_str[i] == ',' and not in_quotes:
            # End of item
            item_str = ''.join(current_item).strip()
            if item_str:
                processed = process_item(item_str)
                if processed is None:
                    return None
                items.append(processed)
            current_item = []
            i += 1
        else:
            current_item.append(value_str[i])
            i += 1
    
    if in_quotes:
        return None
    
    item_str = ''.join(current_item).strip()
    if item_str:
        processed = process_item(item_str)
        if processed is None:
            return None
        items.append(processed)
    
    return items

def process_item(item_str):
    """Process a single item. Returns string or None if error."""
    if item_str.startswith('"') and item_str.endswith('"'):
        # Quoted item
        inner = item_str[1:-1]
        result = []
        i = 0
        while i < len(inner):
            if inner[i] == '"':
                if i + 1 < len(inner) and inner[i + 1] == '"':
                    result.append('"')
                    i += 2
                else:
                    return None
            else:
                result.append(inner[i])
                i += 1
        return ''.join(result)
    elif '"' in item_str:
        return None
    else:
        return item_str

def is_valid_name(name):
    """Check if name contains only letters, digits, -, _, and ."""
    return bool(re.match(r'^[a-zA-Z0-9\-_.]+$', name))
