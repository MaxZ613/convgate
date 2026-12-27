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

    # index assignments by id
    assign_by_id = {a['id']: a for a in assignments}
    # order of assignments
    assign_order = {a['id']: i for i, a in enumerate(assignments)}

    # marks by (student, assignment)
    marks_map = {}
    for m in marks:
        marks_map[(m['student'], m['assignment'])] = m

    # assignments per category, in order
    cat_assignments = {c['name']: [] for c in categories}
    for a in assignments:
        cat_assignments[a['category']].append(a)

    results = []

    for student in students:
        cat_results = []
        cat_result_values = {}  # name -> Fraction or None
        cat_dropped = {}

        for cat in categories:
            cname = cat['name']
            drop = cat['drop']
            alist = cat_assignments[cname]

            regular_marks = []  # list of dict: points(Fraction), max, id, order
            bonus_marks = []

            for a in alist:
                aid = a['id']
                amax = a['max']
                is_bonus = a['bonus']
                due = parse_date(a['due'])

                entry = marks_map.get((student, aid))

                if entry is not None and entry.get('excused'):
                    continue

                if entry is None:
                    if due < as_of:
                        # missing, counts as 0 points
                        points = Fraction(0)
                    else:
                        continue
                else:
                    submitted = parse_date(entry['submitted'])
                    points = Fraction(entry['points'])
                    if submitted > due:
                        days_late = (submitted - due).days
                        deduction = Fraction(late_percent, 100) * amax * days_late
                        max_deduction = Fraction(points, 2)
                        if deduction > max_deduction:
                            deduction = max_deduction
                        points = points - deduction

                item = {
                    'id': aid,
                    'max': amax,
                    'points': points,
                    'order': assign_order[aid],
                }
                if is_bonus:
                    bonus_marks.append(item)
                else:
                    regular_marks.append(item)

            # determine drops among regular_marks
            n = len(regular_marks)
            dropped_ids = []
            kept_regular = list(regular_marks)

            if n > 0:
                actual_drop = drop
                if n - drop < 1:
                    actual_drop = n - 1
                if actual_drop > 0:
                    # sort to find lowest marks
                    # share = points/max, lower share dropped first
                    # tie: higher max dropped first
                    # tie: earlier in assignments order dropped first
                    def sort_key(item):
                        share = Fraction(item['points'], item['max']) if item['max'] != 0 else Fraction(0)
                        return (share, -item['max'], item['order'])

                    sorted_marks = sorted(regular_marks, key=sort_key)
                    to_drop = sorted_marks[:actual_drop]
                    drop_ids_set = set(id(x) for x in to_drop)
                    dropped_ids = [x['id'] for x in to_drop]
                    kept_regular = [x for x in regular_marks if id(x) not in drop_ids_set]

            # sort dropped_ids by assignment order
            dropped_ids_sorted = sorted(dropped_ids, key=lambda aid: assign_order[aid])

            # compute category result
            if len(kept_regular) == 0:
                cat_result_values[cname] = None
            else:
                total_points = sum(x['points'] for x in kept_regular) + sum(x['points'] for x in bonus_marks)
                total_max = sum(x['max'] for x in kept_regular)
                if total_max == 0:
                    result_frac = Fraction(0)
                else:
                    result_frac = Fraction(total_points, total_max)
                if result_frac > 1:
                    result_frac = Fraction(1)
                cat_result_values[cname] = result_frac

            cat_dropped[cname] = dropped_ids_sorted

        # compute total
        weighted_sum = Fraction(0)
        weight_sum = 0
        for cat in categories:
            cname = cat['name']
            rv = cat_result_values[cname]
            if rv is not None:
                weighted_sum += rv * cat['weight']
                weight_sum += cat['weight']

        if weight_sum == 0:
            total_frac = None
        else:
            total_frac = weighted_sum / weight_sum

        # determine grade
        grade = None
        if total_frac is not None:
            total_percent = total_frac * 100
            # find best grade with from <= total_percent
            grade_idx = None
            for i, g in enumerate(grades):
                if g['from'] <= total_percent:
                    grade_idx = i
                    break
            # grades sorted best to worst, from increasing as we go down
            # find first (best) grade whose from <= total
            if grade_idx is None:
                grade_idx = len(grades) - 1

            # lower grade for each category below minimum
            lower_count = 0
            for cat in categories:
                cname = cat['name']
                rv = cat_result_values[cname]
                if rv is not None:
                    if rv * 100 < cat['minimum']:
                        lower_count += 1

            new_idx = grade_idx + lower_count
            if new_idx > len(grades) - 1:
                new_idx = len(grades) - 1

            grade = grades[new_idx]['grade']

        # build output

        def round_tenths(frac_percent):
            # frac_percent is a Fraction representing percent (0-100)
            # convert to tenths: frac_percent * 10
            tenths = frac_percent * 10
            # round half up
            floor_val = tenths.numerator // tenths.denominator
            remainder = tenths - floor_val
            if remainder * 2 >= 1:
                return floor_val + 1
            else:
                return floor_val

        total_out = None
        if total_frac is not None:
            total_percent = total_frac * 100
            total_out = round_tenths(total_percent)

        categories_out = []
        for cat in categories:
            cname = cat['name']
            rv = cat_result_values[cname]
            result_out = None
            if rv is not None:
                result_percent = rv * 100
                result_out = round_tenths(result_percent)
            categories_out.append({
                'name': cname,
                'result': result_out,
                'dropped': cat_dropped[cname],
            })

        results.append({
            'student': student,
            'total': total_out,
            'grade': grade,
            'categories': categories_out,
        })

    return results
