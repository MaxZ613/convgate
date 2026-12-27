def solve(data):
    from datetime import date, timedelta
    from fractions import Fraction
    
    as_of = date.fromisoformat(data["as_of"])
    late_percent = data["late_percent"]
    categories = data["categories"]
    assignments = data["assignments"]
    grades = data["grades"]
    students = data["students"]
    marks = data["marks"]
    
    # Build lookup structures
    assign_by_id = {a["id"]: a for a in assignments}
    assign_index = {a["id"]: i for i, a in enumerate(assignments)}
    cat_by_name = {c["name"]: c for c in categories}
    
    # Group assignments by category
    assigns_by_cat = {c["name"]: [] for c in categories}
    for a in assignments:
        assigns_by_cat[a["category"]].append(a)
    
    # Build marks lookup: (student, assignment) -> mark
    marks_lookup = {}
    for m in marks:
        marks_lookup[(m["student"], m["assignment"])] = m
    
    results = []
    
    for student in students:
        student_cats = []
        cat_results = []  # (weight, result_fraction) for categories with results
        
        for cat in categories:
            cat_name = cat["name"]
            drop = cat["drop"]
            minimum = cat["minimum"]
            cat_assigns = assigns_by_cat[cat_name]
            
            # Compute effective marks for each assignment
            regular_marks = []  # (points_frac_of_max, points, max, assign_index, assign_id)
            bonus_marks = []    # (points, is_bonus)
            dropped_ids = []
            
            for a in cat_assigns:
                aid = a["id"]
                amax = a["max"]
                adue = date.fromisoformat(a["due"])
                is_bonus = a["bonus"]
                
                mark = marks_lookup.get((student, aid))
                
                if mark and mark.get("excused", False):
                    # Excused: left out
                    continue
                
                if mark:
                    pts = mark["points"]
                    submitted = date.fromisoformat(mark["submitted"])
                    # Check if late
                    if submitted > adue:
                        days_late = (submitted - adue).days
                        deduction = days_late * late_percent * amax
                        # deduction as fraction
                        deduction_frac = Fraction(deduction, 100)
                        max_deduction = Fraction(pts, 2)
                        actual_deduction = min(deduction_frac, max_deduction)
                        pts_frac = Fraction(pts) - actual_deduction
                    else:
                        pts_frac = Fraction(pts)
                else:
                    # Missing
                    if adue < as_of:
                        # Due before as_of: counts as 0
                        pts_frac = Fraction(0)
                    else:
                        # Due on or after as_of: left out
                        continue
                
                if is_bonus:
                    bonus_marks.append(pts_frac)
                else:
                    share = Fraction(pts_frac, amax)
                    regular_marks.append((share, amax, assign_index[aid], aid, pts_frac))
            
            # Drop lowest regular marks
            # Sort by: share asc, max desc, assign_index asc
            regular_marks_sorted = sorted(regular_marks, key=lambda x: (x[0], -x[1], x[2]))
            
            num_regular = len(regular_marks_sorted)
            if num_regular == 0:
                keep_count = 0
            else:
                # Keep at least 1
                to_drop = min(drop, num_regular - 1)
                keep_count = num_regular - to_drop
            
            dropped_set = set()
            if num_regular > 0:
                to_drop_count = num_regular - keep_count
                for i in range(to_drop_count):
                    dropped_set.add(regular_marks_sorted[i][3])
            
            # dropped in order of assignments
            dropped_ordered = [a["id"] for a in cat_assigns if a["id"] in dropped_set]
            
            # Compute category result
            if keep_count == 0:
                # No regular marks kept -> no result
                cat_result_frac = None
            else:
                sum_points = Fraction(0)
                sum_max = Fraction(0)
                for rm in regular_marks_sorted[num_regular - keep_count:]:
                    sum_points += rm[4]
                    sum_max += rm[1]
                # Add bonus marks
                for bp in bonus_marks:
                    sum_points += bp
                
                cat_result_frac = sum_points / sum_max
                if cat_result_frac > 1:
                    cat_result_frac = Fraction(1)
            
            # Round result to tenths of percent
            if cat_result_frac is not None:
                # result in tenths of percent
                raw_tenths = cat_result_frac * 1000
                # Round to nearest, half up
                floored = int(raw_tenths)
                remainder = raw_tenths - floored
                if remainder >= Fraction(1, 2):
                    result_int = floored + 1
                else:
                    result_int = floored
                cat_results.append((cat["weight"], cat_result_frac, minimum))
            else:
                result_int = None
            
            student_cats.append({
                "name": cat_name,
                "result": result_int,
                "dropped": dropped_ordered
            })
        
        # Compute total
        if not cat_results:
            total_int = None
            grade_str = None
        else:
            total_weight = sum(w for w, r, m in cat_results)
            weighted_sum = sum(Fraction(w) * r for w, r, m in cat_results)
            total_frac = weighted_sum / total_weight
            
            raw_tenths = total_frac * 1000
            floored = int(raw_tenths)
            remainder = raw_tenths - floored
            if remainder >= Fraction(1, 2):
                total_int = floored + 1
            else:
                total_int = floored
            
            # Find grade based on total_frac * 100
            total_pct = total_frac * 100
            grade_idx = None
            for i, g in enumerate(grades):
                if total_pct >= Fraction(g["from"]):
                    grade_idx = i
                    break
            if grade_idx is None:
                grade_idx = len(grades) - 1
            
            # Lower grade for categories below minimum
            for w, r, minimum in cat_results:
                r_pct = r * 100
                if r_pct < Fraction(minimum):
                    grade_idx = min(grade_idx + 1, len(grades) - 1)
            
            grade_str = grades[grade_idx]["grade"]
        
        results.append({
            "student": student,
            "total": total_int,
            "grade": grade_str,
            "categories": student_cats
        })
    
    return results
