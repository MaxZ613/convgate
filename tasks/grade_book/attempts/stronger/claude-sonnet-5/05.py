from datetime import date
from fractions import Fraction


def parse_date(s):
    y, m, d = s.split('-')
    return date(int(y), int(m), int(d))


def solve(data):
    as_of = parse_date(data['as_of'])
    late_percent = data['late_percent']
    categories = data['categories']
    assignments = data['assignments']
    grades = data['grades']
    students = data['students']
    marks = data['marks']

    # index marks by (student, assignment)
    mark_map = {}
    for m in marks:
        mark_map[(m['student'], m['assignment'])] = m

    # assignments by category, preserving order
    assignments_by_cat = {}
    for cat in categories:
        assignments_by_cat[cat['name']] = []
    for a in assignments:
        assignments_by_cat[a['category']].append(a)

    results = []

    for student in students:
        cat_results = []
        cat_result_values = {}  # name -> Fraction result (0..100 capped) or None

        for cat in categories:
            cat_name = cat['name']
            cat_assignments = assignments_by_cat[cat_name]
            drop = cat['drop']

            # compute marks for this student in this category
            regular_marks = []  # list of dict: points(Fraction), max, order_index, assignment_id
            bonus_marks = []  # list of (points, assignment_id) - just points matter

            for idx, a in enumerate(cat_assignments):
                aid = a['id']
                amax = a['max']
                due = parse_date(a['due'])
                is_bonus = a['bonus']

                entry = mark_map.get((student, aid))

                if entry is not None and entry.get('excused'):
                    continue  # left out entirely

                if entry is None:
                    # missing work
                    if due < as_of:
                        points = Fraction(0)
                    else:
                        continue  # left out
                else:
                    submitted = parse_date(entry['submitted'])
                    pts = Fraction(entry['points'])
                    if submitted > due:
                        days_late = (submitted - due).days
                        deduction = Fraction(late_percent, 100) * days_late * amax
                        max_deduction = pts / 2
                        if deduction > max_deduction:
                            deduction = max_deduction
                        points = pts - deduction
                    else:
                        points = pts

                if is_bonus:
                    bonus_marks.append(points)
                else:
                    regular_marks.append({
                        'points': points,
                        'max': amax,
                        'order_index': idx,
                        'id': aid
                    })

            # determine drops among regular_marks
            n_regular = len(regular_marks)
            dropped_ids = []

            if n_regular == 0:
                # no regular marks -> no result
                cat_result_values[cat_name] = None
                cat_results.append({
                    'name': cat_name,
                    'result': None,
                    'dropped': []
                })
                continue

            actual_drop = drop
            if actual_drop >= n_regular:
                actual_drop = n_regular - 1  # keep at least one

            if actual_drop > 0:
                # sort to find lowest marks
                # share = points/max ascending (lowest first)
                # tie-break: higher max dropped first
                # tie-break: earlier in assignments list dropped first
                def sort_key(m):
                    share = m['points'] / m['max']
                    return (share, -m['max'], m['order_index'])

                sorted_marks = sorted(regular_marks, key=sort_key)
                to_drop = sorted_marks[:actual_drop]
                dropped_set = set(id(m) for m in to_drop)
                dropped_ids_unsorted = [m['id'] for m in to_drop]
                # need dropped ids in order of assignments
                remaining_marks = [m for m in regular_marks if id(m) not in dropped_set]
            else:
                dropped_set = set()
                remaining_marks = regular_marks

            # dropped_ids in order of assignments
            dropped_order_indices = []
            if actual_drop > 0:
                for m in regular_marks:
                    if id(m) in dropped_set:
                        dropped_order_indices.append((m['order_index'], m['id']))
                dropped_order_indices.sort()
                dropped_ids = [x[1] for x in dropped_order_indices]

            # compute category result
            sum_points = sum(m['points'] for m in remaining_marks) + sum(bonus_marks)
            sum_max = sum(m['max'] for m in remaining_marks)

            if sum_max == 0:
                # shouldn't happen since n_regular > 0 means remaining_marks has at least 1
                cat_result_values[cat_name] = None
                result_out = None
            else:
                result_frac = sum_points / sum_max * 100
                if result_frac > 100:
                    result_frac = Fraction(100)
                cat_result_values[cat_name] = result_frac

                # round to tenths of percent
                tenths = result_frac * 10
                # round half up
                floor_val = tenths.numerator // tenths.denominator
                remainder = tenths - floor_val
                if remainder * 2 >= 1:
                    result_tenths = floor_val + 1
                else:
                    result_tenths = floor_val
                result_out = result_tenths

            cat_results.append({
                'name': cat_name,
                'result': result_out,
                'dropped': dropped_ids
            })

        # compute total
        total_weight = 0
        weighted_sum = Fraction(0)
        has_any_result = False

        for cat in categories:
            cat_name = cat['name']
            res = cat_result_values.get(cat_name)
            if res is not None:
                has_any_result = True
                weighted_sum += res * cat['weight']
                total_weight += cat['weight']

        if not has_any_result or total_weight == 0:
            total_out = None
            grade_out = None
        else:
            total_frac = weighted_sum / total_weight

            # round to tenths
            tenths = total_frac * 10
            floor_val = tenths.numerator // tenths.denominator
            remainder = tenths - floor_val
            if remainder * 2 >= 1:
                total_tenths = floor_val + 1
            else:
                total_tenths = floor_val
            total_out = total_tenths

            # determine grade based on total_frac (exact, not rounded)
            # find best grade whose from <= total
            grade_idx = None
            for i, g in enumerate(grades):
                if g['from'] <= total_frac:
                    grade_idx = i
                    break
            if grade_idx is None:
                grade_idx = len(grades) - 1

            # lower grade for each category below minimum
            lower_count = 0
            for cat in categories:
                cat_name = cat['name']
                res = cat_result_values.get(cat_name)
                if res is not None and res < cat['minimum']:
                    lower_count += 1

            grade_idx = min(grade_idx + lower_count, len(grades) - 1)
            grade_out = grades[grade_idx]['grade']

        results.append({
            'student': student,
            'total': total_out,
            'grade': grade_out,
            'categories': cat_results
        })

    return results
