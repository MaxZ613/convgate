import re
import json

def solve(data):
    text = data["text"]
    
    # Split into raw lines (1-indexed)
    raw_lines = text.split('\n')
    
    # Step 1: Join continuation lines
    # Each entry: (line_number, content)
    joined_lines = []
    i = 0
    while i < len(raw_lines):
        line = raw_lines[i]
        line_num = i + 1
        # Check if line ends with backslash
        while line.endswith('\\'):
            line = line[:-1]  # remove backslash
            i += 1
            if i < len(raw_lines):
                next_line = raw_lines[i]
                # Remove spaces at start of next line
                next_line = next_line.lstrip(' ')
                line = line + next_line
            else:
                break
        joined_lines.append((line_num, line))
        i += 1
    
    # Step 2: Process comments and trim
    # Quoted text: from " to next " on the line
    # # outside quoted text starts comment if first char or directly after space
    
    def remove_comment(line):
        # Parse through line, tracking quoted sections
        result = []
        in_quote = False
        j = 0
        while j < len(line):
            ch = line[j]
            if in_quote:
                if ch == '"':
                    in_quote = False
                result.append(ch)
                j += 1
            else:
                if ch == '"':
                    in_quote = True
                    result.append(ch)
                    j += 1
                elif ch == '#':
                    # Check if it's a comment starter
                    # Must be first char of line or directly after a space
                    pos = len(result)
                    if pos == 0 or (pos > 0 and result[-1] == ' '):
                        # Start of comment, remove rest
                        break
                    else:
                        result.append(ch)
                        j += 1
                else:
                    result.append(ch)
                    j += 1
        return ''.join(result).strip()
    
    NAME_RE = re.compile(r'^[A-Za-z0-9\-_.]+$')
    
    # Sections stored as ordered dict: name -> list of (key, [items])
    # We need insertion order of sections and keys
    section_order = []  # list of section names in order first seen
    sections = {}  # name -> dict with 'key_order': list, 'keys': dict key->[items]
    
    # Start with empty string section
    current_section = ''
    
    errors = []
    
    def get_or_create_section(name):
        if name not in sections:
            section_order.append(name)
            sections[name] = {'key_order': [], 'keys': {}}
        return sections[name]
    
    # Initialize empty section
    get_or_create_section('')
    
    def parse_items(value_str):
        # Split by commas not in quotes, then process each item
        items = []
        current = []
        in_quote = False
        j = 0
        while j < len(value_str):
            ch = value_str[j]
            if in_quote:
                if ch == '"':
                    in_quote = False
                current.append(ch)
                j += 1
            else:
                if ch == '"':
                    in_quote = True
                    current.append(ch)
                    j += 1
                elif ch == ',':
                    items.append(''.join(current))
                    current = []
                    j += 1
                else:
                    current.append(ch)
                    j += 1
        items.append(''.join(current))
        
        # Process each item
        result = []
        for item in items:
            item = item.strip()
            if item.startswith('"'):
                # Must end with quote
                if not item.endswith('"') or len(item) < 2:
                    return None  # error
                inner = item[1:-1]
                # Process escaped quotes: "" -> "
                # Single " not allowed
                processed = []
                k = 0
                while k < len(inner):
                    if inner[k] == '"':
                        if k + 1 < len(inner) and inner[k+1] == '"':
                            processed.append('"')
                            k += 2
                        else:
                            return None  # single quote inside - error
                    else:
                        processed.append(inner[k])
                        k += 1
                result.append(''.join(processed))
            else:
                # No quotes allowed
                if '"' in item:
                    return None  # error
                if item != '':
                    result.append(item)
        return result
    
    for line_num, raw in joined_lines:
        line = remove_comment(raw)
        if line == '':
            continue
        
        if line.startswith('['):
            # Section header
            if line.endswith(']'):
                name = line[1:-1].strip()
                if name == '' or not NAME_RE.match(name):
                    errors.append(line_num)
                else:
                    current_section = name
                    get_or_create_section(name)
            else:
                errors.append(line_num)
        else:
            # Field or error
            eq_pos = line.find('=')
            if eq_pos == -1:
                errors.append(line_num)
                continue
            
            key_part = line[:eq_pos]
            value_part = line[eq_pos+1:]
            
            # Check for += operator
            if key_part.endswith('+'):
                op = '+='
                key = key_part[:-1].strip().lower()
            else:
                op = '='
                key = key_part.strip().lower()
            
            if key == '' or not NAME_RE.match(key):
                errors.append(line_num)
                continue
            
            items = parse_items(value_part)
            if items is None:
                errors.append(line_num)
                continue
            
            sec = get_or_create_section(current_section)
            
            if op == '=':
                if items:
                    if key in sec['keys']:
                        sec['key_order'].remove(key)
                    sec['keys'][key] = items
                    sec['key_order'].append(key)
                else:
                    # Remove key
                    if key in sec['keys']:
                        sec['key_order'].remove(key)
                        del sec['keys'][key]
            else:  # +=
                if items:
                    if key not in sec['keys']:
                        sec['keys'][key] = items
                        sec['key_order'].append(key)
                    else:
                        sec['keys'][key].extend(items)
    
    # Build output
    result_sections = []
    for name in section_order:
        sec = sections[name]
        if not sec['key_order']:
            continue
        fields = []
        for key in sec['key_order']:
            fields.append({'key': key, 'items': sec['keys'][key]})
        result_sections.append({'name': name, 'fields': fields})
    
    return {'sections': result_sections, 'errors': sorted(errors)}
