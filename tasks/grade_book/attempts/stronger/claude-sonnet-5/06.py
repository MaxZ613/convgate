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

    assign_by_id = {a['id']: a for a in assignments}
    # index for ordering
    assign_order = {a['id']: i for i, a in enumerate(assignments)}

    marks_by_student = {}
    for m in marks:
        marks_by_student.setdefault(m['student'], {})[m['assignment']] = m

    cat_assignments = {c['name']: [] for c in categories}
    for a in assignments:
        cat_assignments[a['category']].append(a)

    results = []

    for student in students:
        smarks = marks_by_student.get(student, {})
        cat_results = []
        cat_result_values = []  # (weight, result_fraction) for categories with result

        for cat in categories:
            cname = cat['name']
            drop_n = cat['drop']
            cat_assigns = cat_assignments[cname]

            regular_marks = []  # list of dicts: id, points(after deduction), max, share
            bonus_marks = []  # list of dicts: id, points, max

            for a in cat_assigns:
                aid = a['id']
                mark = smarks.get(aid)
                is_bonus = a['bonus']
                due = parse_date(a['due'])

                if mark is not None and mark.get('excused'):
                    continue

                if mark is None:
                    if due < as_of:
                        points = Fraction(0)
                        submitted = None
                    else:
                        continue
                else:
                    points = Fraction(mark['points'])
                    submitted = parse_date(mark['submitted'])

                # compute late deduction
                if submitted is not None and submitted > due:
                    days_late = (submitted - due).days
                    deduction = Fraction(late_percent, 100) * a['max'] * days_late
                    max_deduction = points / 2
                    if deduction > max_deduction:
                        deduction = max_deduction
                    points = points - deduction

                entry = {
                    'id': aid,
                    'points': points,
                    'max': a['max'],
                    'order': assign_order[aid],
                }

                if is_bonus:
                    bonus_marks.append(entry)
                else:
                    share = points / a['max']
                    entry['share'] = share
                    regular_marks.append(entry)

            # determine drops among regular_marks
            dropped_ids = []
            n_regular = len(regular_marks)
            if n_regular == 0:
                # no regular marks -> no result
                cat_results.append({
                    'name': cname,
                    'result': None,
                    'dropped': []
                })
                continue

            # how many to drop
            actual_drop = drop_n
            if n_regular - drop_n < 1:
                actual_drop = n_regular - 1
            if actual_drop < 0:
                actual_drop = 0

            # sort to find lowest marks
            # compare by share, then higher max first (dropped first), then earlier order
            sorted_marks = sorted(
                regular_marks,
                key=lambda e: (e['share'], -e['max'], e['order'])
            )

            to_drop = sorted_marks[:actual_drop]
            dropped_id_set = set(e['id'] for e in to_drop)

            kept_regular = [e for e in regular_marks if e['id'] not in dropped_id_set]

            # dropped ids in order of assignments
            dropped_ids = [a['id'] for a in cat_assigns if a['id'] in dropped_id_set]

            sum_points = sum(e['points'] for e in kept_regular) + sum(e['points'] for e in bonus_marks)
            sum_max = sum(e['max'] for e in kept_regular)

            if sum_max == 0:
                # shouldn't happen since n_regular>=1, max>=1
                result_val = None
            else:
                result_frac = sum_points / sum_max
                if result_frac > 1:
                    result_frac = Fraction(1)
                result_val = result_frac

            cat_results.append({
                'name': cname,
                'result': result_val,
                'dropped': dropped_ids
            })

            if result_val is not None:
                cat_result_values.append((cat['weight'], result_val, cat['minimum']))

        # compute total
        if len(cat_result_values) == 0:
            total_val = None
        else:
            total_weight = sum(w for w, r, m in cat_result_values)
            total_sum = sum(w * r for w, r, m in cat_result_values)
            if total_weight == 0:
                total_val = None
            else:
                total_val = total_sum / total_weight

        # determine grade
        grade_val = None
        if total_val is not None:
            total_percent = total_val * 100
            # find best grade whose from <= total_percent
            chosen_idx = None
            for i, g in enumerate(grades):
                if g['from'] <= total_percent:
                    chosen_idx = i
                    break
            if chosen_idx is None:
                chosen_idx = len(grades) - 1

            # count categories below minimum
            lower_count = 0
            for w, r, minimum in cat_result_values:
                if r * 100 < minimum:
                    lower_count += 1

            new_idx = chosen_idx + lower_count
            if new_idx > len(grades) - 1:
                new_idx = len(grades) - 1

            grade_val = grades[new_idx]['grade']

        # format output
        def round_tenths(frac_val):
            # frac_val is a fraction representing a proportion (0 to 1)
            # convert to tenths of percent: frac_val * 1000
            tenths = frac_val * 1000
            # round to nearest integer, half rounds up
            num = tenths.numerator
            den = tenths.denominator
            # floor division with rounding half up
            # tenths = num/den
            q, r = divmod(num, den)
            if 2 * r >= den:
                q += 1
            return q

        out_categories = []
        for cr in cat_results:
            if cr['result'] is None:
                out_categories.append({
                    'name': cr['name'],
                    'result': None,
                    'dropped': cr['dropped']
                })
            else:
                out_categories.append({
                    'name': cr['name'],
                    'result': round_tenths(cr['result']),
                    'dropped': cr['dropped']
                })

        total_out = None
        if total_val is not None:
            total_out = round_tenths(total_val)

        results.append({
            'student': student,
            'total': total_out,
            'grade': grade_val,
            'categories': out_categories
        })

    return results
