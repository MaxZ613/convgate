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

    cat_by_name = {c['name']: c for c in categories}
    assign_by_id = {a['id']: a for a in assignments}

    # index assignments by category, preserving order
    assigns_by_cat = {c['name']: [] for c in categories}
    for a in assignments:
        assigns_by_cat[a['category']].append(a)

    # marks lookup: (student, assignment) -> mark
    mark_lookup = {}
    for m in marks:
        mark_lookup[(m['student'], m['assignment'])] = m

    results = []

    for student in students:
        cat_results = []  # list of (name, result_fraction_or_none, dropped_ids)
        cat_result_map = {}

        for cat in categories:
            cname = cat['name']
            drop = cat['drop']
            cat_assigns = assigns_by_cat[cname]

            regular_marks = []  # dict with points, max, assign_id, order_idx
            bonus_marks = []

            for idx, a in enumerate(cat_assigns):
                aid = a['id']
                due = parse_date(a['due'])
                amax = a['max']
                is_bonus = a['bonus']

                key = (student, aid)
                if key in mark_lookup:
                    m = mark_lookup[key]
                    if m['excused']:
                        continue
                    points = m['points']
                    submitted = parse_date(m['submitted'])
                    if submitted > due:
                        days_late = (submitted - due).days
                        deduction = Fraction(late_percent, 100) * amax * days_late
                        max_deduction = Fraction(points, 1) * Fraction(1, 2)
                        if deduction > max_deduction:
                            deduction = max_deduction
                        points_final = Fraction(points) - deduction
                    else:
                        points_final = Fraction(points)
                else:
                    # missing work
                    if due < as_of:
                        points_final = Fraction(0)
                    else:
                        continue

                entry = {
                    'id': aid,
                    'points': points_final,
                    'max': amax,
                    'idx': idx,
                }
                if is_bonus:
                    bonus_marks.append(entry)
                else:
                    regular_marks.append(entry)

            # determine drop count
            n_regular = len(regular_marks)
            if n_regular == 0:
                actual_drop = 0
            else:
                actual_drop = min(drop, n_regular - 1)

            # sort to find lowest marks
            # share = points/max ascending; tie: higher max first; tie: earlier idx first
            def sort_key(e):
                share = e['points'] / e['max'] if e['max'] != 0 else Fraction(0)
                return (share, -e['max'], e['idx'])

            sorted_regular = sorted(regular_marks, key=sort_key)
            dropped_entries = sorted_regular[:actual_drop]
            kept_regular = sorted_regular[actual_drop:]

            dropped_ids_set = set(e['id'] for e in dropped_entries)
            # dropped ids in order of assignments list
            dropped_ids = [a['id'] for a in cat_assigns if a['id'] in dropped_ids_set]

            if n_regular == 0:
                cat_result = None
            else:
                total_points = sum((e['points'] for e in kept_regular), Fraction(0))
                total_points += sum((e['points'] for e in bonus_marks), Fraction(0))
                total_max = sum((e['max'] for e in kept_regular), 0)
                if total_max == 0:
                    cat_result = None
                else:
                    result_frac = total_points / total_max
                    if result_frac > 1:
                        result_frac = Fraction(1)
                    cat_result = result_frac

            cat_results.append({
                'name': cname,
                'result': cat_result,
                'dropped': dropped_ids,
            })
            cat_result_map[cname] = cat_result

        # compute total
        weighted_sum = Fraction(0)
        weight_sum = 0
        for cat in categories:
            cname = cat['name']
            r = cat_result_map[cname]
            if r is not None:
                weighted_sum += r * cat['weight']
                weight_sum += cat['weight']

        if weight_sum == 0:
            total_frac = None
        else:
            total_frac = weighted_sum / weight_sum

        # determine grade
        if total_frac is None:
            grade_name = None
        else:
            total_percent = total_frac * 100
            # find best grade with from <= total_percent
            grade_idx = None
            for i, g in enumerate(grades):
                if g['from'] <= total_percent:
                    grade_idx = i
                    break
            if grade_idx is None:
                grade_idx = len(grades) - 1

            # check minimums, lower grade for each category below minimum
            lower_count = 0
            for cat in categories:
                cname = cat['name']
                r = cat_result_map[cname]
                if r is not None:
                    if r * 100 < cat['minimum']:
                        lower_count += 1

            final_idx = grade_idx + lower_count
            if final_idx > len(grades) - 1:
                final_idx = len(grades) - 1

            grade_name = grades[final_idx]['grade']

        # round total and results to tenths of percent
        def round_to_tenths(frac):
            if frac is None:
                return None
            # frac is a fraction representing a proportion (0 to 1)
            # convert to tenths of percent: frac * 1000
            val = frac * 1000
            # round half up
            floor_val = val.numerator // val.denominator
            remainder = val - floor_val
            if remainder * 2 >= 1:
                return floor_val + 1
            else:
                return floor_val

        total_out = round_to_tenths(total_frac)

        categories_out = []
        for cr in cat_results:
            result_out = round_to_tenths(cr['result'])
            categories_out.append({
                'name': cr['name'],
                'result': result_out,
                'dropped': cr['dropped'],
            })

        results.append({
            'student': student,
            'total': total_out,
            'grade': grade_name,
            'categories': categories_out,
        })

    return results
