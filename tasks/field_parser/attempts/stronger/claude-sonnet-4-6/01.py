import re

def solve(data):
    text = data["text"]
    
    # Split into raw lines
    raw_lines = text.split('\n')
    
    # Join continuation lines, track original line numbers
    joined = []  # (line_number, content)
    i = 0
    while i < len(raw_lines):
        line_num = i + 1
        content = raw_lines[i]
        # Remove trailing backslash and join
        while content.endswith('\\'):
            content = content[:-1]  # remove backslash
            i += 1
            if i < len(raw_lines):
                next_line = raw_lines[i].lstrip(' ')
                content = content + next_line
            # if no more lines, backslash just removed
        joined.append((line_num, content))
        i += 1
    
    NAME_RE = re.compile(r'^[A-Za-z0-9\-_.]+$')
    
    def remove_comment(line):
        # Remove comment: # at start or directly after space, outside quotes
        result = []
        in_quote = False
        j = 0
        while j < len(line):
            c = line[j]
            if c == '"':
                in_quote = not in_quote
                result.append(c)
            elif c == '#' and not in_quote:
                # Check if it's a comment starter
                if j == 0 or (j > 0 and line[j-1] == ' '):
                    break  # comment starts here
                else:
                    result.append(c)
            else:
                result.append(c)
            j += 1
        return ''.join(result).strip()
    
    def parse_items(value_str):
        # Split by commas outside quotes, parse each item
        items = []
        current = []
        in_quote = False
        j = 0
        while j < len(value_str):
            c = value_str[j]
            if c == '"' and not in_quote:
                in_quote = True
                current.append(c)
            elif c == '"' and in_quote:
                in_quote = False
                current.append(c)
            elif c == ',' and not in_quote:
                items.append(''.join(current))
                current = []
            else:
                current.append(c)
            j += 1
        items.append(''.join(current))
        
        result = []
        for item in items:
            item = item.strip()
            if item.startswith('"'):
                # Must end with quote
                if not item.endswith('"') or len(item) < 2:
                    return None  # error
                inner = item[1:-1]
                # Process: "" -> ", single " not allowed
                parsed = []
                k = 0
                while k < len(inner):
                    if inner[k] == '"':
                        if k+1 < len(inner) and inner[k+1] == '"':
                            parsed.append('"')
                            k += 2
                        else:
                            return None  # single quote inside - error
                    else:
                        parsed.append(inner[k])
                        k += 1
                result.append(''.join(parsed))
            else:
                if '"' in item:
                    return None  # unquoted item can't contain quotes
                if item != '':
                    result.append(item)
        return result
    
    # Now process joined lines
    sections_order = []  # list of section names in order first seen
    sections = {}  # name -> dict of key -> (order_index, [items])
    current_section = ''
    sections_order.append('')
    sections[''] = {}  # key -> {'order': int, 'items': list}
    section_key_order = {'': []}  # section -> list of keys in order
    
    errors = []
    
    for line_num, line in joined:
        # Remove comment
        processed = remove_comment(line)
        
        if not processed:
            continue  # blank
        
        if processed.startswith('['):
            # Section header
            if processed.endswith(']'):
                name = processed[1:-1].strip()
                if name and NAME_RE.match(name):
                    if name not in sections:
                        sections_order.append(name)
                        sections[name] = {}
                        section_key_order[name] = []
                    current_section = name
                else:
                    errors.append(line_num)
            else:
                errors.append(line_num)
        elif '=' in processed:
            # Field
            eq_pos = processed.index('=')
            key_part = processed[:eq_pos]
            value_part = processed[eq_pos+1:]
            
            is_append = key_part.endswith('+')
            if is_append:
                key_part = key_part[:-1]
            
            key = key_part.strip().lower()
            
            if not key or not NAME_RE.match(key):
                errors.append(line_num)
                continue
            
            items = parse_items(value_part)
            if items is None:
                errors.append(line_num)
                continue
            
            sec = sections[current_section]
            key_ord = section_key_order[current_section]
            
            if is_append:
                if key not in sec:
                    if items:
                        sec[key] = items
                        key_ord.append(key)
                else:
                    sec[key] = sec[key] + items
            else:
                if items:
                    if key in sec:
                        # Move to end
                        key_ord.remove(key)
                        key_ord.append(key)
                    else:
                        key_ord.append(key)
                    sec[key] = items
                else:
                    if key in sec:
                        key_ord.remove(key)
                        del sec[key]
        else:
            errors.append(line_num)
    
    # Build output
    result_sections = []
    for sname in sections_order:
        sec = sections[sname]
        key_ord = section_key_order[sname]
        if not sec:
            continue
        fields = []
        for k in key_ord:
            if k in sec:
                fields.append({"key": k, "items": sec[k]})
        if fields:
            result_sections.append({"name": sname, "fields": fields})
    
    return {"sections": result_sections, "errors": sorted(errors)}
