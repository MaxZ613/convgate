def solve(data):
    from datetime import date, timedelta
    from fractions import Fraction
    
    as_of = date.fromisoformat(data["as_of"])
    late_percent = data["late_percent"]
    categories = data["categories"]
    assignments = data["assignments"]
    grades_list = data["grades"]
    students = data["students"]
    marks_data = data["marks"]
    
    # Build lookup structures
    cat_by_name = {c["name"]: c for c in categories}
    assign_by_id = {a["id"]: a for a in assignments}
    assign_order = {a["id"]: i for i, a in enumerate(assignments)}
    
    # Build marks lookup: (student, assignment) -> mark
    marks_lookup = {}
    for m in marks_data:
        marks_lookup[(m["student"], m["assignment"])] = m
    
    results = []
    
    for student in students:
        student_cats = []
        
        for cat in categories:
            cat_name = cat["name"]
            drop = cat["drop"]
            
            # Get all assignments in this category
            cat_assigns = [a for a in assignments if a["category"] == cat_name]
            
            # Process each assignment for this student
            regular_marks = []  # (points_frac, max, assign_id, assign_index)
            bonus_marks = []    # (points_after_deduction, assign_id)
            
            for a in cat_assigns:
                a_id = a["id"]
                a_max = a["max"]
                a_due = date.fromisoformat(a["due"])
                a_bonus = a["bonus"]
                a_idx = assign_order[a_id]
                
                key = (student, a_id)
                
                if key in marks_lookup:
                    m = marks_lookup[key]
                    if m["excused"]:
                        continue  # excused, leave out
                    
                    points = Fraction(m["points"])
                    submitted = date.fromisoformat(m["submitted"])
                    
                    # Check if late
                    if submitted > a_due:
                        days_late = (submitted - a_due).days
                        deduction = Fraction(days_late * late_percent * a_max, 100)
                        max_deduction = Fraction(points, 2)
                        deduction = min(deduction, max_deduction)
                        points = points - deduction
                else:
                    # Missing
                    if a_due >= as_of:
                        continue  # due on or after as_of, leave out
                    # Missing and past due: 0 points
                    points = Fraction(0)
                
                if a_bonus:
                    bonus_marks.append((points, a_id, a_idx))
                else:
                    share = Fraction(points, a_max)
                    regular_marks.append((share, a_max, a_id, a_idx, points))
            
            # Drop lowest regular marks
            # Sort for dropping: lowest share first, then highest max first, then earliest in assignments
            # We need to drop `drop` marks, but keep at least 1
            num_regular = len(regular_marks)
            
            if num_regular == 0:
                # No regular marks -> no result
                student_cats.append({"name": cat_name, "result": None, "dropped": []})
                continue
            
            # Sort to find which to drop
            # Drop criteria: lowest share, then highest max, then earliest assignment index
            sorted_for_drop = sorted(regular_marks, key=lambda x: (x[0], -x[1], x[3]))
            
            num_to_drop = min(drop, num_regular - 1)
            
            dropped_marks = sorted_for_drop[:num_to_drop]
            kept_marks = sorted_for_drop[num_to_drop:]
            
            dropped_ids = [m[2] for m in dropped_marks]
            # Sort dropped_ids by assignment order
            dropped_ids_sorted = sorted(dropped_ids, key=lambda aid: assign_order[aid])
            
            # Calculate result
            sum_points = sum(m[4] for m in kept_marks)
            sum_max = sum(Fraction(m[1]) for m in kept_marks)
            
            # Add bonus points
            for bp, b_id, b_idx in bonus_marks:
                sum_points += bp
            
            # Result = sum_points / sum_max (sum_max > 0 since we have at least 1 regular mark)
            result_frac = sum_points / sum_max
            if result_frac > 1:
                result_frac = Fraction(1)
            
            student_cats.append({"name": cat_name, "result": result_frac, "dropped": dropped_ids_sorted})
        
        # Compute total
        cats_with_result = [(cat, sc) for cat, sc in zip(categories, student_cats) if sc["result"] is not None]
        
        if not cats_with_result:
            total = None
            grade = None
        else:
            weighted_sum = sum(Fraction(cat["weight"]) * sc["result"] for cat, sc in cats_with_result)
            weight_total = sum(Fraction(cat["weight"]) for cat, sc in cats_with_result)
            total_frac = weighted_sum / weight_total
            
            # Find grade
            total_percent = total_frac * 100
            grade = None
            for g in grades_list:
                if total_percent >= Fraction(g["from"]):
                    grade = g["grade"]
                    break
            
            # Lower grade for categories below minimum
            for cat, sc in zip(categories, student_cats):
                if sc["result"] is None:
                    continue
                result_percent = sc["result"] * 100
                if result_percent < Fraction(cat["minimum"]):
                    # Lower by one step
                    if grade is not None:
                        curr_idx = next(i for i, g in enumerate(grades_list) if g["grade"] == grade)
                        if curr_idx + 1 < len(grades_list):
                            grade = grades_list[curr_idx + 1]["grade"]
            
            # Round total to nearest tenth, half up
            # total_frac is 0..1, multiply by 1000 for tenths of percent
            total_tenths = total_frac * 1000
            # Round half up
            import math
            floor_val = int(total_tenths)
            remainder = total_tenths - floor_val
            if remainder >= Fraction(1, 2):
                total = floor_val + 1
            else:
                total = floor_val
        
        # Round category results
        rounded_cats = []
        for sc in student_cats:
            if sc["result"] is None:
                rounded_cats.append({"name": sc["name"], "result": None, "dropped": sc["dropped"]})
            else:
                r = sc["result"] * 1000
                floor_r = int(r)
                rem = r - floor_r
                if rem >= Fraction(1, 2):
                    rounded_r = floor_r + 1
                else:
                    rounded_r = floor_r
                rounded_cats.append({"name": sc["name"], "result": rounded_r, "dropped": sc["dropped"]})
        
        results.append({"student": student, "total": total, "grade": grade, "categories": rounded_cats})
    
    return results
