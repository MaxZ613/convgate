import re

def solve(data):
    text = data["text"]
    
    # Step 1: Split into raw lines and join continuation lines
    raw_lines = text.split('\n')
    
    # Join continuation lines, tracking original line numbers
    joined = []  # list of (line_number, content)
    i = 0
    while i < len(raw_lines):
        line = raw_lines[i]
        line_num = i + 1
        while line.endswith('\\'):
            line = line[:-1]  # remove backslash
            i += 1
            if i < len(raw_lines):
                next_line = raw_lines[i].lstrip(' ')
                line = line + next_line
            else:
                break
        joined.append((line_num, line))
        i += 1
    
    # Process comments and strip
    def process_line(content):
        result = []
        in_quote = False
        idx = 0
        while idx < len(content):
            ch = content[idx]
            if in_quote:
                result.append(ch)
                if ch == '"':
                    in_quote = False
                idx += 1
            else:
                if ch == '"':
                    in_quote = True
                    result.append(ch)
                    idx += 1
                elif ch == '#':
                    if idx == 0 or content[idx-1] == ' ':
                        break
                    else:
                        result.append(ch)
                        idx += 1
                else:
                    result.append(ch)
                    idx += 1
        processed = ''.join(result).strip()
        return processed
    
    valid_name = re.compile(r'^[A-Za-z0-9\-_.]+$')
    
    section_order = []
    sections = {}
    
    def get_or_create_section(name):
        if name not in sections:
            sections[name] = {'order': [], 'keys': {}}
            section_order.append(name)
    
    get_or_create_section('')
    current_section = ''
    errors = []
    
    def parse_value(value_str):
        """Parse comma-separated items, respecting quotes. Returns list or None on error."""
        result = []
        idx = 0
        n = len(value_str)
        
        # Handle empty input
        if n == 0:
            return []
        
        # We'll parse item by item
        # After each item, we expect comma or end
        first = True
        while True:
            # Skip leading spaces
            while idx < n and value_str[idx] == ' ':
                idx += 1
            
            if idx >= n:
                if not first:
                    # trailing comma, empty unquoted item -> skip
                    pass
                break
            
            if value_str[idx] == '"':
                # Quoted item
                idx += 1
                chars = []
                closed = False
                while idx < n:
                    ch = value_str[idx]
                    if ch == '"':
                        if idx + 1 < n and value_str[idx+1] == '"':
                            chars.append('"')
                            idx += 2
                        else:
                            idx += 1
                            closed = True
                            break
                    else:
                        chars.append(ch)
                        idx += 1
                if not closed:
                    return None
                item_val = ''.join(chars)
                # After closing quote, skip spaces, expect comma or end
                while idx < n and value_str[idx] == ' ':
                    idx += 1
                if idx < n and value_str[idx] != ',':
                    return None
                result.append(item_val)
            else:
                # Unquoted item - read until comma
                start = idx
                while idx < n and value_str[idx] != ',':
                    if value_str[idx] == '"':
                        return None
                    idx += 1
                item_str = value_str[start:idx].strip()
                if item_str:
                    result.append(item_str)
            
            first = False
            # Expect comma or end
            if idx < n:
                if value_str[idx] == ',':
                    idx += 1
                else:
                    break  # shouldn't happen for unquoted, already broke for quoted
        
        return result
    
    for line_num, content in joined:
        processed = process_line(content)
        if not processed:
            continue
        
        if processed.startswith('['):
            if not processed.endswith(']'):
                errors.append(line_num)
                continue
            name = processed[1:-1].strip()
            if not name or not valid_name.match(name):
                errors.append(line_num)
                continue
            get_or_create_section(name)
            current_section = name
        else:
            eq_pos = processed.find('=')
            if eq_pos == -1:
                errors.append(line_num)
                continue
            
            key_part = processed[:eq_pos]
            value_part = processed[eq_pos+1:]
            
            if key_part.endswith('+'):
                op = '+='
                key_str = key_part[:-1].strip().lower()
            else:
                op = '='
                key_str = key_part.strip().lower()
            
            if not key_str or not valid_name.match(key_str):
                errors.append(line_num)
                continue
            
            items = parse_value(value_part)
            if items is None:
                errors.append(line_num)
                continue
            
            sec = sections[current_section]
            
            if op == '=':
                if not items:
                    if key_str in sec['keys']:
                        sec['order'].remove(key_str)
                        del sec['keys'][key_str]
                else:
                    if key_str in sec['keys']:
                        sec['order'].remove(key_str)
                    sec['order'].append(key_str)
                    sec['keys'][key_str] = items
            else:  # +=
                if items:
                    if key_str not in sec['keys']:
                        sec['order'].append(key_str)
                        sec['keys'][key_str] = list(items)
                    else:
                        sec['keys'][key_str].extend(items)
    
    result_sections = []
    for name in section_order:
        sec = sections[name]
        if not sec['order']:
            continue
        fields = [{'key': k, 'items': sec['keys'][k]} for k in sec['order']]
        result_sections.append({'name': name, 'fields': fields})
    
    return {'sections': result_sections, 'errors': sorted(errors)}
