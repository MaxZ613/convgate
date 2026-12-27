def solve(data):
    import re
    
    text = data["text"]
    raw_lines = text.split('\n')
    
    # Step 1: Join continuation lines
    joined_lines = []
    i = 0
    while i < len(raw_lines):
        line = raw_lines[i]
        line_num = i + 1
        while line.endswith('\\'):
            line = line[:-1]
            i += 1
            if i < len(raw_lines):
                line = line + raw_lines[i].lstrip(' ')
            else:
                break
        joined_lines.append((line_num, line))
        i += 1
    
    NAME_RE = re.compile(r'^[A-Za-z0-9_.-]+$')
    
    def valid_name(s):
        return bool(s) and bool(NAME_RE.match(s))
    
    def process_line(line):
        result = []
        in_quote = False
        for idx in range(len(line)):
            ch = line[idx]
            if in_quote:
                if ch == '"':
                    in_quote = False
                result.append(ch)
            else:
                if ch == '"':
                    in_quote = True
                    result.append(ch)
                elif ch == '#' and (idx == 0 or line[idx - 1] == ' '):
                    break
                else:
                    result.append(ch)
        return ''.join(result).strip()
    
    def parse_items(value_str):
        result = []
        idx = 0
        n = len(value_str)
        
        while True:
            while idx < n and value_str[idx] == ' ':
                idx += 1
            
            if idx >= n:
                break
            
            if value_str[idx] == '"':
                idx += 1
                item_chars = []
                closed = False
                while idx < n:
                    ch = value_str[idx]
                    if ch == '"':
                        if idx + 1 < n and value_str[idx + 1] == '"':
                            item_chars.append('"')
                            idx += 2
                        else:
                            idx += 1
                            closed = True
                            break
                    else:
                        item_chars.append(ch)
                        idx += 1
                if not closed:
                    return None
                while idx < n and value_str[idx] == ' ':
                    idx += 1
                if idx < n and value_str[idx] != ',':
                    return None
                result.append(''.join(item_chars))
                if idx >= n:
                    break
                idx += 1
            else:
                item_chars = []
                while idx < n and value_str[idx] != ',':
                    ch = value_str[idx]
                    if ch == '"':
                        return None
                    item_chars.append(ch)
                    idx += 1
                item_str = ''.join(item_chars).strip()
                if item_str:
                    result.append(item_str)
                if idx >= n:
                    break
                idx += 1
        
        return result
    
    sections_order = []
    sections = {}
    errors = []
    
    def get_or_create_section(name):
        if name not in sections:
            sections[name] = {'key_order': [], 'keys': {}}
            sections_order.append(name)
        return sections[name]
    
    get_or_create_section('')
    current_section = ''
    
    for line_num, raw in joined_lines:
        line = process_line(raw)
        
        if not line:
            continue
        
        if line.startswith('['):
            if line.endswith(']') and len(line) >= 2:
                name = line[1:-1].strip()
                if valid_name(name):
                    current_section = name
                    get_or_create_section(name)
                else:
                    errors.append(line_num)
            else:
                errors.append(line_num)
        elif '=' in line:
            eq_pos = line.index('=')
            key_part = line[:eq_pos]
            value_part = line[eq_pos + 1:]
            
            if key_part.endswith('+'):
                op = '+='
                key = key_part[:-1].strip().lower()
            else:
                op = '='
                key = key_part.strip().lower()
            
            if not valid_name(key):
                errors.append(line_num)
                continue
            
            items = parse_items(value_part)
            if items is None:
                errors.append(line_num)
                continue
            
            sec = get_or_create_section(current_section)
            
            if op == '=':
                if not items:
                    if key in sec['keys']:
                        sec['key_order'].remove(key)
                        del sec['keys'][key]
                else:
                    if key in sec['keys']:
                        sec['key_order'].remove(key)
                    sec['key_order'].append(key)
                    sec['keys'][key] = items
            else:
                if items:
                    if key not in sec['keys']:
                        sec['key_order'].append(key)
                        sec['keys'][key] = list(items)
                    else:
                        sec['keys'][key].extend(items)
        else:
            errors.append(line_num)
    
    out_sections = []
    for name in sections_order:
        sec = sections[name]
        if not sec['key_order']:
            continue
        fields = [{'key': k, 'items': sec['keys'][k]} for k in sec['key_order']]
        out_sections.append({'name': name, 'fields': fields})
    
    return {'sections': out_sections, 'errors': sorted(errors)}
