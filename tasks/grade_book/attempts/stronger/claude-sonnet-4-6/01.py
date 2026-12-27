from datetime import date, timedelta
from fractions import Fraction

def solve(data):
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
    cat_assigns = {c["name"]: [] for c in categories}
    for a in assignments:
        cat_assigns[a["category"]].append(a)
    
    # Build marks lookup: (student, assignment) -> mark
    marks_lookup = {}
    for m in marks:
        marks_lookup[(m["student"], m["assignment"])] = m
    
    results = []
    
    for student in students:
        student_cats = []
        
        for cat in categories:
            cat_name = cat["name"]
            drop = cat["drop"]
            
            # Get all assignments in this category
            cat_assignment_list = cat_assigns[cat_name]
            
            # Build effective marks for this student
            # Each entry: (assignment, points_after_deduction, is_bonus)
            regular_marks = []  # (assign, points, share_fraction)
            bonus_marks = []    # (assign, points)
            
            for a in cat_assignment_list:
                aid = a["id"]
                due = date.fromisoformat(a["due"])
                is_bonus = a["bonus"]
                
                mark = marks_lookup.get((student, aid))
                
                if mark and mark.get("excused", False):
                    continue  # excused, leave out
                
                if mark:
                    raw_points = mark["points"]
                    submitted = date.fromisoformat(mark["submitted"])
                    # Check if late
                    if submitted > due:
                        days_late = (submitted - due).days
                        deduction = Fraction(days_late * late_percent * a["max"], 100)
                        max_deduction = Fraction(raw_points, 2)
                        actual_deduction = min(deduction, max_deduction)
                        points = Fraction(raw_points) - actual_deduction
                    else:
                        points = Fraction(raw_points)
                else:
                    # Missing
                    if due < as_of:
                        points = Fraction(0)
                    else:
                        continue  # due on or after as_of, leave out
                
                if is_bonus:
                    bonus_marks.append((a, points))
                else:
                    share = Fraction(points, a["max"])
                    regular_marks.append((a, points, share))
            
            # Determine dropped marks
            # Drop 'drop' lowest regular marks, but keep at least 1
            n_regular = len(regular_marks)
            actual_drop = min(drop, max(0, n_regular - 1))
            
            # Sort to find which to drop
            # Sort by: share ascending, then max descending, then assignment order ascending
            def drop_key(entry):
                a, pts, share = entry
                return (share, -a["max"], assign_index[a["id"]])
            
            sorted_regular = sorted(regular_marks, key=drop_key)
            dropped_set = set()
            dropped_assignments = []
            
            for i in range(actual_drop):
                dropped_set.add(sorted_regular[i][0]["id"])
            
            # Collect dropped in order of assignments
            dropped_in_order = [a["id"] for a in cat_assignment_list 
                               if a["id"] in dropped_set and not a["bonus"]]
            
            # Calculate result
            kept_regular = [(a, pts, share) for a, pts, share in regular_marks 
                           if a["id"] not in dropped_set]
            
            if not kept_regular:
                # No regular marks, no result
                result = None
            else:
                sum_points = sum(pts for a, pts, share in kept_regular)
                sum_points += sum(pts for a, pts in bonus_marks)
                sum_max = sum(Fraction(a["max"]) for a, pts, share in kept_regular)
                result = sum_points / sum_max
                if result > 1:
                    result = Fraction(1)
            
            student_cats.append({
                "cat": cat,
                "result": result,
                "dropped": dropped_in_order
            })
        
        # Calculate total
        weighted_sum = Fraction(0)
        total_weight = 0
        has_result = False
        for sc in student_cats:
            if sc["result"] is not None:
                weighted_sum += sc["result"] * sc["cat"]["weight"]
                total_weight += sc["cat"]["weight"]
                has_result = True
        
        if not has_result:
            total = None
            grade = None
        else:
            total_frac = weighted_sum / total_weight  # as fraction of 1
            total_tenths = total_frac * 1000
            # Round to nearest, half up
            import math
            total_int = int(total_tenths + Fraction(1,2))
            total = total_int
            
            # Find grade
            total_percent = total_frac * 100
            grade_idx = None
            for i, g in enumerate(grades):
                if total_percent >= g["from"]:
                    grade_idx = i
                    break
            if grade_idx is None:
                grade_idx = len(grades) - 1
            
            # Lower grade for categories below minimum
            for sc in student_cats:
                if sc["result"] is not None:
                    result_percent = sc["result"] * 100
                    minimum = sc["cat"]["minimum"]
                    if result_percent < minimum:
                        grade_idx = min(grade_idx + 1, len(grades) - 1)
            
            grade = grades[grade_idx]["grade"]
        
        # Build output categories
        out_cats = []
        for sc in student_cats:
            result = sc["result"]
            if result is None:
                result_out = None
            else:
                result_tenths = result * 1000
                result_out = int(result_tenths + Fraction(1,2))
            out_cats.append({
                "name": sc["cat"]["name"],
                "result": result_out,
                "dropped": sc["dropped"]
            })
        
        results.append({
            "student": student,
            "total": total if has_result else None,
            "grade": grade,
            "categories": out_cats
        })
    
    return results
