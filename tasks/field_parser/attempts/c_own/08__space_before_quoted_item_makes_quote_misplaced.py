import re
from typing import Any

def solve(data: dict[str, Any]) -> dict[str, Any]:
    text = data["text"]
    
    # Split into lines
    lines = text.split('\n')
    
    # Join continued lines (lines ending with backslash)
    joined_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        line_num = i + 1
        
        while i < len(lines) and lines[i].endswith('\\'):
            line = line[:-1]  # Remove trailing backslash
            i += 1
            if i < len(lines):
                next_line = lines[i].lstrip(' ')
                line += next_line
        
        joined_lines.append((line_num, line))
        i += 1
    
    # Process lines
    sections = {}  # name -> {key -> items}
    section_order = []  # Track order of first appearance
    errors = []
    current_section = ""
    
    if "" not in sections:
        sections[""] = {}
        section_order.append("")
    
    valid_name_pattern = re.compile(r'^[a-zA-Z0-9\-_.]+$')
    
    for line_num, line in joined_lines:
        # Remove comments and handle quotes
        in_quotes = False
        processed = []
        i = 0
        while i < len(line):
            char = line[i]
            if char == '"':
                in_quotes = not in_quotes
                processed.append(char)
            elif char == '#' and not in_quotes:
                # Check if # is at start or directly after space
                if i == 0 or (i > 0 and line[i-1] == ' '):
                    break
                processed.append(char)
            else:
                processed.append(char)
            i += 1
        
        line = ''.join(processed)
        line = line.strip()
        
        # Skip blank lines
        if not line:
            continue
        
        # Check for section header
        if line.startswith('['):
            if not line.endswith(']'):
                errors.append(line_num)
                continue
            
            section_name = line[1:-1].strip()
            
            if not section_name or not valid_name_pattern.match(section_name):
                errors.append(line_num)
                continue
            
            current_section = section_name
            if current_section not in sections:
                sections[current_section] = {}
                section_order.append(current_section)
            continue
        
        # It's a field line
        # Find the = or +=
        eq_idx = line.find('=')
        if eq_idx == -1:
            errors.append(line_num)
            continue
        
        is_append = False
        if eq_idx > 0 and line[eq_idx - 1] == '+':
            is_append = True
            key_part = line[:eq_idx - 1]
        else:
            key_part = line[:eq_idx]
        
        key = key_part.strip().lower()
        
        if not key or not valid_name_pattern.match(key):
            errors.append(line_num)
            continue
        
        value_part = line[eq_idx + 1:]
        
        if any(p.strip()[:1] == '"' and p.count('"') % 2 == 0 and not re.fullmatch(r'"(?:[^"]|"")*"', p.strip()) for p in re.findall(r'(?:[^",]|"[^"]*"?)+', value_part)):
            errors.append(line_num)
            continue
        if value_part.count('"') % 2:
            errors.append(line_num)
            continue
        # Parse items from value
        items = []
        current_item = []
        in_quotes = False
        i = 0
        
        while i < len(value_part):
            char = value_part[i]
            
            if char == '"':
                if not in_quotes and not current_item:
                    # Start of quoted item
                    in_quotes = True
                    i += 1
                    while i < len(value_part):
                        if value_part[i] == '"':
                            if i + 1 < len(value_part) and value_part[i + 1] == '"':
                                current_item.append('"')
                                i += 2
                            else:
                                in_quotes = False
                                i += 1
                                break
                        else:
                            current_item.append(value_part[i])
                            i += 1
                    items.append(''.join(current_item))
                    current_item = []
                else:
                    # Quote in unquoted item is an error
                    errors.append(line_num)
                    break
            elif char == ',' and not in_quotes:
                item_str = ''.join(current_item).strip()
                if item_str:
                    items.append(item_str)
                current_item = []
                i += 1
            else:
                current_item.append(char)
                i += 1
        else:
            # Finished without error
            item_str = ''.join(current_item).strip()
            if item_str:
                items.append(item_str)
        
        if line_num in errors:
            continue
        
        # Update section
        if is_append and not items:
            pass
        elif is_append:
            if key not in sections[current_section]:
                sections[current_section][key] = []
            sections[current_section][key].extend(items)
        else:
            if items:
                sections[current_section].pop(key, None)
                sections[current_section][key] = items
            else:
                sections[current_section].pop(key, None)
    
    # Build output
    result_sections = []
    for section_name in section_order:
        section_data = sections[section_name]
        if not section_data:
            continue
        
        fields = []
        for key, items in section_data.items():
            fields.append({"key": key, "items": items})
        
        result_sections.append({"name": section_name, "fields": fields})
    
    return {
        "sections": result_sections,
        "errors": sorted(errors)
    }
