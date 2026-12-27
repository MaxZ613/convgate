import re

def solve(data):
    text = data["text"]
    raw_lines = text.split('\n')
    
    joined = []
    i = 0
    while i < len(raw_lines):
        line = raw_lines[i]
        start_num = i + 1
        while line.endswith('\\'):
            line = line[:-1]
            i += 1
            if i < len(raw_lines):
                next_line = raw_lines[i].lstrip(' ')
                line = line + next_line
            else:
                break
        joined.append((start_num, line))
        i += 1
    
    def process_line(line):
        result = []
        in_quote = False
        j = 0
        while j < len(line):
            c = line[j]
            if c == '"':
                in_quote = not in_quote
                result.append(c)
            elif c == '#' and not in_quote:
                if j == 0 or line[j-1] == ' ':
                    break
                else:
                    result.append(c)
            else:
                result.append(c)
            j += 1
        processed = ''.join(result).strip()
        return processed if processed else None
    
    valid_name = re.compile(r'^[a-zA-Z0-9\-_.]+$')
    
    section_order = ['']
    section_keys_order = {'': []}
    section_data = {'': {}}
    
    current_section = ''
    errors = []
    
    def get_or_create_section(name):
        if name not in section_data:
            section_order.append(name)
            section_keys_order[name] = []
            section_data[name] = {}
    
    def parse_items(value_str):
        items_raw = []
        current = []
        in_q = False
        j = 0
        while j < len(value_str):
            c = value_str[j]
            if c == '"':
                in_q = not in_q
                current.append(c)
            elif c == ',' and not in_q:
                items_raw.append(''.join(current))
                current = []
            else:
                current.append(c)
            j += 1
        items_raw.append(''.join(current))
        
        result = []
        for item in items_raw:
            item = item.strip()
            if item.startswith('"'):
                if len(item) < 2 or not item.endswith('"'):
                    return None
                inner = item[1:-1]
                k = 0
                parsed = []
                while k < len(inner):
                    if inner[k] == '"':
                        if k + 1 < len(inner) and inner[k+1] == '"':
                            parsed.append('"')
                            k += 2
                        else:
                            return None
                    else:
                        parsed.append(inner[k])
                        k += 1
                result.append(''.join(parsed))
            else:
                if '"' in item:
                    return None
                if item != '':
                    result.append(item)
        return result
    
    for (line_num, raw) in joined:
        processed = process_line(raw)
        if processed is None:
            continue
        
        if processed.startswith('['):
            if not processed.endswith(']'):
                errors.append(line_num)
            else:
                name = processed[1:-1].strip()
                if not name or not valid_name.match(name):
                    errors.append(line_num)
                else:
                    current_section = name
                    get_or_create_section(name)
        else:
            eq_pos = processed.find('=')
            if eq_pos < 0:
                errors.append(line_num)
                continue
            
            key_part = processed[:eq_pos]
            value_part = processed[eq_pos+1:]
            
            is_append = key_part.endswith('+')
            if is_append:
                key_part = key_part[:-1]
            
            key = key_part.strip().lower()
            
            if not key or not valid_name.match(key):
                errors.append(line_num)
                continue
            
            items = parse_items(value_part)
            if items is None:
                errors.append(line_num)
                continue
            
            sec = current_section
            if is_append:
                if key not in section_data[sec]:
                    section_keys_order[sec].append(key)
                    section_data[sec][key] = list(items)
                else:
                    if items:
                        section_data[sec][key].extend(items)
            else:
                if key in section_data[sec]:
                    section_keys_order[sec].remove(key)
                if items:
                    section_keys_order[sec].append(key)
                    section_data[sec][key] = list(items)
                else:
                    if key in section_data[sec]:
                        del section_data[sec][key]
    
    out_sections = []
    for name in section_order:
        keys = section_keys_order[name]
        if not keys:
            continue
        fields = []
        for k in keys:
            fields.append({"key": k, "items": section_data[name][k]})
        out_sections.append({"name": name, "fields": fields})
    
    return {"sections": out_sections, "errors": sorted(errors)}
