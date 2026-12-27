from datetime import date
from fractions import Fraction


def parse_date(s):
    y, m, d = map(int, s.split('-'))
    return date(y, m, d)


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
    assign_order = {a['id']: i for i, a in enumerate(assignments)}

    # group assignments by category
    cat_assignments = {c['name']: [] for c in categories}
    for a in assignments:
        cat_assignments[a['category']].append(a)

    # index marks by (student, assignment)
    mark_by_sa = {}
    for m in marks:
        mark_by_sa[(m['student'], m['assignment'])] = m

    result = []

    for student in students:
        cat_results = []
        cat_result_values = {}  # name -> Fraction or None

        for cat in categories:
            name = cat['name']
            cat_assigns = cat_assignments[name]

            # compute effective marks for this student in this category
            regular_marks = []  # list of (assignment_id, points_frac, max_val, order_idx)
            bonus_marks = []  # list of (points_frac, max_val)

            for a in cat_assigns:
                aid = a['id']
                amax = a['max']
                due = parse_date(a['due'])
                is_bonus = a['bonus']

                entry = mark_by_sa.get((student, aid))

                if entry is not None and entry.get('excused'):
                    continue  # excused, left out

                if entry is None:
                    # missing work
                    if due < as_of:
                        points = Fraction(0)
                        submitted = None
                    else:
                        continue  # left out
                else:
                    points = Fraction(entry['points'])
                    submitted = parse_date(entry['submitted'])

                if entry is not None and submitted is not None and submitted > due:
                    days_late = (submitted - due).days
                    deduction = Fraction(late_percent, 100) * amax * days_late
                    max_deduction = points / 2
                    if deduction > max_deduction:
                        deduction = max_deduction
                    points = points - deduction

                order_idx = assign_order[aid]

                if is_bonus:
                    bonus_marks.append((points, amax))
                else:
                    regular_marks.append((aid, points, amax, order_idx))

            # determine drops among regular marks
            drop_n = cat['drop']
            dropped_ids = []

            if regular_marks:
                n_regular = len(regular_marks)
                max_droppable = n_regular - 1  # at least one kept
                actual_drop = min(drop_n, max_droppable)
                if actual_drop < 0:
                    actual_drop = 0

                if actual_drop > 0:
                    # sort by: share ascending (lowest first to drop),
                    # tie-break: higher max first, then earlier order_idx first
                    def sort_key(item):
                        aid, points, amax, order_idx = item
                        share = points / amax
                        return (share, -amax, order_idx)

                    sorted_marks = sorted(regular_marks, key=sort_key)
                    to_drop = sorted_marks[:actual_drop]
                    dropped_ids = [item[0] for item in to_drop]
                    dropped_id_set = set(dropped_ids)
                    kept_regular = [item for item in regular_marks if item[0] not in dropped_id_set]
                else:
                    kept_regular = regular_marks

                # order dropped_ids by assignment order in input
                dropped_ids_sorted = sorted(dropped_ids, key=lambda aid: assign_order[aid])

                sum_points = sum(item[1] for item in kept_regular)
                sum_max = sum(item[2] for item in kept_regular)

                # add bonus points
                for bp, bmax in bonus_marks:
                    sum_points += bp

                if sum_max == 0:
                    cat_result = None
                else:
                    res = sum_points / sum_max
                    if res > 1:
                        res = Fraction(1)
                    cat_result = res

                cat_result_values[name] = cat_result
                dropped_output = dropped_ids_sorted
            else:
                # no regular marks -> no result
                cat_result_values[name] = None
                dropped_output = []

            cat_results.append({
                'name': name,
                'result_frac': cat_result_values[name],
                'dropped': dropped_output
            })

        # compute total
        weighted_sum = Fraction(0)
        weight_total = 0
        any_result = False
        for cat, cr in zip(categories, cat_results):
            if cr['result_frac'] is not None:
                any_result = True
                weighted_sum += cr['result_frac'] * cat['weight']
                weight_total += cat['weight']

        if any_result and weight_total > 0:
            total_frac = weighted_sum / weight_total
        else:
            total_frac = None

        # determine grade
        grade_name = None
        if total_frac is not None:
            total_percent = total_frac * 100  # as fraction, in percent

            # find best grade where from <= total_percent
            # grades listed best to worst, from decreasing
            chosen_idx = None
            for i, g in enumerate(grades):
                if g['from'] <= total_percent:
                    chosen_idx = i
                    break

            if chosen_idx is None:
                chosen_idx = len(grades) - 1

            # lower by one step for each category below minimum (only one step total)
            lower = False
            for cat, cr in zip(categories, cat_results):
                if cr['result_frac'] is not None:
                    minimum = cat['minimum']
                    result_percent = cr['result_frac'] * 100
                    if result_percent < minimum:
                        lower = True
                        break

            if lower:
                chosen_idx = min(chosen_idx + 1, len(grades) - 1)

            grade_name = grades[chosen_idx]['grade']

        # round total to tenths of percent
        def round_to_tenths(frac):
            # frac is a fraction representing a ratio (0 to 1), convert to tenths of percent
            # tenths of percent = frac * 1000
            val = frac * 1000
            # round half up
            floor_val = val.numerator // val.denominator
            remainder = val - floor_val
            half = Fraction(1, 2)
            if remainder > half:
                return floor_val + 1
            elif remainder == half:
                return floor_val + 1
            else:
                return floor_val

        total_output = None
        if total_frac is not None:
            total_output = round_to_tenths(total_frac)

        categories_output = []
        for cr in cat_results:
            result_output = None
            if cr['result_frac'] is not None:
                result_output = round_to_tenths(cr['result_frac'])
            categories_output.append({
                'name': cr['name'],
                'result': result_output,
                'dropped': cr['dropped']
            })

        result.append({
            'student': student,
            'total': total_output,
            'grade': grade_name,
            'categories': categories_output
        })

    return result
