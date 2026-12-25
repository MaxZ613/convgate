from datetime import datetime
from functools import cmp_to_key

def solve(data):
    releases = data['releases']
    limits = data['limits']
    current = data['current']
    today = datetime.strptime(data['today'], '%Y-%m-%d').date()
    wait = data['wait']
    
    def parse_version(v):
        """Parse version string into (number_parts, stage, counter)"""
        if '-' in v:
            num_part, stage_part = v.split('-', 1)
        else:
            num_part = v
            stage_part = None
        
        num_parts = tuple(map(int, num_part.split('.')))
        # Pad to 4 parts
        num_parts = num_parts + (0,) * (4 - len(num_parts))
        
        if stage_part is None:
            stage = None
            counter = 1
        else:
            # Extract stage name and counter
            stage = ''
            for i, c in enumerate(stage_part):
                if c.isalpha():
                    stage += c
                else:
                    counter = int(stage_part[i:]) if i < len(stage_part) else 1
                    break
            else:
                counter = 1
        
        return (num_parts, stage, counter)
    
    def version_key(v):
        """Return a comparable key for a version"""
        num_parts, stage, counter = parse_version(v)
        stage_order = {None: 3, 'preview': 0, 'beta': 1, 'rc': 2, 'fix': 4}
        return (num_parts, stage_order.get(stage, -1), counter)
    
    def compare_versions(v1, v2):
        """Compare two versions. Returns -1 if v1 < v2, 0 if equal, 1 if v1 > v2"""
        key1 = version_key(v1)
        key2 = version_key(v2)
        if key1 < key2:
            return -1
        elif key1 > key2:
            return 1
        else:
            return 0
    
    def is_unfinished(v):
        """Check if version is unfinished (preview, beta, rc)"""
        _, stage, _ = parse_version(v)
        return stage in ('preview', 'beta', 'rc')
    
    def get_number(v):
        """Get number parts of version"""
        num_parts, _, _ = parse_version(v)
        return num_parts
    
    def meets_limit(release_version, limit):
        """Check if release meets a limit"""
        kind = limit['kind']
        limit_version = limit['version']
        
        if kind == 'from':
            return compare_versions(release_version, limit_version) >= 0
        elif kind == 'below':
            cmp = compare_versions(release_version, limit_version)
            if cmp >= 0:
                return False
            # If limit has no stage and same number, unfinished versions don't meet
            limit_num = get_number(limit_version)
            release_num = get_number(release_version)
            if limit_num == release_num and is_unfinished(release_version):
                _, limit_stage, _ = parse_version(limit_version)
                if limit_stage is None:
                    return False
            return True
        elif kind == 'upto':
            limit_num = get_number(limit_version)
            release_num = get_number(release_version)
            # Compare only as many parts as written in limit_version
            limit_str = limit_version
            limit_parts = len(limit_str.split('.'))
            release_parts = release_num[:limit_parts]
            limit_parts_tuple = limit_num[:limit_parts]
            return release_parts <= limit_parts_tuple
        elif kind == 'not':
            return compare_versions(release_version, limit_version) != 0
        return True
    
    def is_on_offer(rel):
        """Check if release is on offer"""
        version = rel['version']
        released = datetime.strptime(rel['released'], '%Y-%m-%d').date()
        withdrawn = rel['withdrawn']
        
        # Check all limits
        for limit in limits:
            if not meets_limit(version, limit):
                return False
        
        # Unfinished unless a from limit has same unfinished number
        if is_unfinished(version):
            same_num_unfinished = False
            rel_num = get_number(version)
            for limit in limits:
                if limit['kind'] == 'from':
                    limit_version = limit['version']
                    if is_unfinished(limit_version) and get_number(limit_version) == rel_num:
                        same_num_unfinished = True
                        break
            if not same_num_unfinished:
                return False
        
        # Withdrawn unless equal to current
        if withdrawn and (current is None or compare_versions(version, current) != 0):
            return False
        
        # Wait period (fix doesn't wait)
        _, stage, _ = parse_version(version)
        if stage != 'fix':
            days_passed = (today - released).days
            if days_passed <= wait:
                return False
        
        return True
    
    # Filter releases on offer
    offered_rels = [rel for rel in releases if is_on_offer(rel)]
    offered_rels.sort(key=lambda r: version_key(r['version']), reverse=True)
    offered_rels.sort(key=lambda r: r['build'])
    
    offered = [{'version': r['version'], 'build': r['build']} for r in offered_rels]
    
    # Determine pick
    pick = None
    if current is None:
        # Pick from highest line
        if offered_rels:
            highest_line = get_number(offered_rels[0]['version'])[0]
            candidates = [r for r in offered_rels if get_number(r['version'])[0] == highest_line]
            candidates.sort(key=lambda r: (version_key(r['version']), r['build']), reverse=True)
            if candidates:
                best = candidates[0]
                pick = {'version': best['version'], 'build': best['build']}
    else:
        # Pick from lowest line with release >= current
        candidates = [r for r in offered_rels if compare_versions(r['version'], current) >= 0]
        if candidates:
            lowest_line = min(get_number(r['version'])[0] for r in candidates)
            line_candidates = [r for r in candidates if get_number(r['version'])[0] == lowest_line]
            line_candidates.sort(key=lambda r: (version_key(r['version']), r['build']), reverse=True)
            best = line_candidates[0]
            pick = {'version': best['version'], 'build': best['build']}
    
    return {'offered': offered, 'pick': pick}
