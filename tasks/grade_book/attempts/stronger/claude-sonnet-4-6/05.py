def solve(data):
    from datetime import date, timedelta
    from fractions import Fraction
    
    as_of = date.fromisoformat(data["as_of"])
    late_percent = data["late_percent"]
    categories = data["categories"]
    assignments = data["assignments"]
    grades_list = data["grades"]
    students = data["students"]
    marks_list = data["marks"]
    
    # Build lookup structures
    assign_by_id = {a["id"]: a for a in assignments}
    cat_by_name = {c["name"]: c for c in categories}
    assign_order = {a["id"]: i for i, a in enumerate(assignments)}
    
    # Build marks lookup: (student, assignment) -> mark
    marks_lookup = {}
    for m in marks_list:
        marks_lookup[(m["student"], m["assignment"])] = m
    
    results = []
    
    for student in students:
        student_cats = []
        cat_results = []  # (result_fraction or None, weight)
        
        for cat in categories:
            cat_name = cat["name"]
            drop = cat["drop"]
            minimum = cat["minimum"]
            
            # Get assignments in this category (in assignment order)
            cat_assigns = [a for a in assignments if a["category"] == cat_name]
            
            # Process each assignment for this student
            regular_marks = []  # (points_fraction, max, assign_index, assign_id)
            bonus_marks = []    # (points_fraction, max)
            
            for a in cat_assigns:
                aid = a["id"]
                amax = a["max"]
                adue = date.fromisoformat(a["due"])
                is_bonus = a["bonus"]
                aidx = assign_order[aid]
                
                key = (student, aid)
                if key in marks_lookup:
                    m = marks_lookup[key]
                    if m["excused"]:
                        continue  # excused, leave out
                    pts = Fraction(m["points"])
                    submitted = date.fromisoformat(m["submitted"])
                    # Check if late
                    if submitted > adue:
                        days_late = (submitted - adue).days
                        deduction = Fraction(days_late * late_percent * amax, 100)
                        max_deduction = Fraction(pts, 2)
                        actual_deduction = min(deduction, max_deduction)
                        pts = pts - actual_deduction
                else:
                    # Missing
                    if adue < as_of:
                        # due before as_of: counts as 0
                        pts = Fraction(0)
                    else:
                        # due on as_of or later: leave out
                        continue
                
                if is_bonus:
                    bonus_marks.append((pts, amax))
                else:
                    regular_marks.append((pts, amax, aidx, aid))
            
            # Drop lowest regular marks
            # Sort by: points/max ascending, then max descending, then assign_order ascending
            def drop_key(mark):
                pts, amax, aidx, aid = mark
                share = Fraction(pts, amax)
                return (share, -amax, aidx)
            
            regular_marks_sorted = sorted(regular_marks, key=drop_key)
            
            num_regular = len(regular_marks)
            # At least one regular mark is kept
            if num_regular == 0:
                num_to_drop = 0
            else:
                num_to_drop = min(drop, num_regular - 1)
            
            dropped_marks = regular_marks_sorted[:num_to_drop]
            kept_marks = regular_marks_sorted[num_to_drop:]
            
            dropped_ids = sorted([m[3] for m in dropped_marks], key=lambda aid: assign_order[aid])
            
            # Compute category result
            if len(kept_marks) == 0:
                # No regular marks kept
                result_frac = None
            else:
                sum_pts = sum(m[0] for m in kept_marks) + sum(m[0] for m in bonus_marks)
                sum_max = sum(Fraction(m[1]) for m in kept_marks)
                result_frac = Fraction(sum_pts, sum_max)
                if result_frac > 1:
                    result_frac = Fraction(1)
            
            student_cats.append({
                "name": cat_name,
                "result_frac": result_frac,
                "minimum": minimum,
                "dropped": dropped_ids,
                "weight": cat["weight"]
            })
        
        # Compute total
        cats_with_results = [(c["result_frac"], c["weight"]) for c in student_cats if c["result_frac"] is not None]
        
        if not cats_with_results:
            total_frac = None
            grade_str = None
        else:
            weighted_sum = sum(r * w for r, w in cats_with_results)
            total_weight = sum(w for _, w in cats_with_results)
            total_frac = Fraction(weighted_sum, total_weight)
            
            # Find grade
            total_percent = total_frac * 100
            grade_str = None
            for g in grades_list:
                if total_percent >= g["from"]:
                    grade_str = g["grade"]
                    break
            
            # Lower grade for categories below minimum
            for c in student_cats:
                if c["result_frac"] is not None:
                    result_percent = c["result_frac"] * 100
                    if result_percent < c["minimum"]:
                        # Lower by one step
                        current_idx = next(i for i, g in enumerate(grades_list) if g["grade"] == grade_str)
                        new_idx = min(current_idx + 1, len(grades_list) - 1)
                        grade_str = grades_list[new_idx]["grade"]
        
        # Format output
        def round_half_up(frac):
            # Round to nearest integer, half rounds up
            # frac is a Fraction, multiply by 1 (already in tenths of percent space we do *1000)
            floor_val = int(frac)
            remainder = frac - floor_val
            if remainder >= Fraction(1, 2):
                return floor_val + 1
            return floor_val
        
        total_out = None
        if total_frac is not None:
            total_out = round_half_up(total_frac * 1000)
        
        cats_out = []
        for c in student_cats:
            result_out = None
            if c["result_frac"] is not None:
                result_out = round_half_up(c["result_frac"] * 1000)
            cats_out.append({
                "name": c["name"],
                "result": result_out,
                "dropped": c["dropped"]
            })
        
        results.append({
            "student": student,
            "total": total_out,
            "grade": grade_str,
            "categories": cats_out
        })
    
    return results
