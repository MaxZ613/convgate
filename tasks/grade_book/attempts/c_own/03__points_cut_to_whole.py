import json
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    as_of = datetime.strptime(data["as_of"], "%Y-%m-%d").date()
    late_percent = data["late_percent"]
    categories = data["categories"]
    assignments = data["assignments"]
    grades = data["grades"]
    students = data["students"]
    marks = data["marks"]
    
    # Build lookup structures
    assignment_map = {a["id"]: a for a in assignments}
    marks_by_student_assignment = {}
    for mark in marks:
        marks_by_student_assignment[(mark["student"], mark["assignment"])] = mark
    
    results = []
    
    for student in students:
        student_result = {"student": student, "total": None, "grade": None, "categories": []}
        
        category_results = {}
        category_dropped = {}
        
        # Process each category
        for category in categories:
            cat_name = category["name"]
            cat_weight = category["weight"]
            cat_drop = category["drop"]
            cat_minimum = category["minimum"]
            
            # Get all assignments in this category
            cat_assignments = [a for a in assignments if a["category"] == cat_name]
            
            # Collect marks for this student in this category
            student_marks_in_cat = []
            
            for assignment in cat_assignments:
                assign_id = assignment["id"]
                assign_max = assignment["max"]
                assign_due = datetime.strptime(assignment["due"], "%Y-%m-%d").date()
                is_bonus = assignment["bonus"]
                
                # Check if student has a mark for this assignment
                mark_entry = marks_by_student_assignment.get((student, assign_id))
                
                if mark_entry and mark_entry["excused"]:
                    # Excused, skip
                    continue
                
                if mark_entry:
                    # Has a mark entry
                    points = mark_entry["points"]
                    submitted = datetime.strptime(mark_entry["submitted"], "%Y-%m-%d").date()
                    
                    # Apply late deduction
                    if submitted > assign_due:
                        days_late = (submitted - assign_due).days
                        deduction = Decimal(days_late) * Decimal(late_percent) * Decimal(assign_max) / Decimal(100)
                        # Deduction never more than half the points given
                        max_deduction = Decimal(points) / Decimal(2)
                        deduction = min(deduction, max_deduction)
                        points = int(Decimal(points) - deduction)
                else:
                    # No mark entry
                    if assign_due < as_of:
                        # Missing work due on/before as_of
                        points = 0
                    else:
                        # Not yet due, skip
                        continue
                
                student_marks_in_cat.append({
                    "assignment_id": assign_id,
                    "points": points,
                    "max": assign_max,
                    "is_bonus": is_bonus,
                    "index": assignments.index(assignment)
                })
            
            # Separate regular and bonus marks
            regular_marks = [m for m in student_marks_in_cat if not m["is_bonus"]]
            bonus_marks = [m for m in student_marks_in_cat if m["is_bonus"]]
            
            # If no regular marks, no category result
            if not regular_marks:
                category_results[cat_name] = None
                category_dropped[cat_name] = []
            else:
                # Determine which marks to drop
                # Sort by: share (ascending), then max (descending), then index (ascending)
                regular_marks_sorted = sorted(
                    regular_marks,
                    key=lambda m: (
                        Decimal(m["points"]) / Decimal(m["max"]),
                        -m["max"],
                        m["index"]
                    )
                )
                
                # Drop at most cat_drop marks, but keep at least 1
                num_to_drop = min(cat_drop, len(regular_marks_sorted) - 1)
                dropped_marks = regular_marks_sorted[:num_to_drop]
                kept_marks = regular_marks_sorted[num_to_drop:]
                
                # Calculate category result
                total_points = sum(m["points"] for m in kept_marks) + sum(m["points"] for m in bonus_marks)
                total_max = sum(m["max"] for m in kept_marks)
                
                category_percent = Decimal(total_points) / Decimal(total_max) * Decimal(100)
                category_percent = min(category_percent, Decimal(100))
                
                category_results[cat_name] = category_percent
                category_dropped[cat_name] = [m["assignment_id"] for m in sorted(dropped_marks, key=lambda m: m["index"])]
        
        # Calculate total
        weighted_sum = Decimal(0)
        weight_sum = Decimal(0)
        
        for category in categories:
            cat_name = category["name"]
            if cat_name in category_results and category_results[cat_name] is not None:
                weighted_sum += category_results[cat_name] * Decimal(category["weight"])
                weight_sum += Decimal(category["weight"])
        
        if weight_sum > 0:
            total = weighted_sum / weight_sum
            total_rounded = int((total * Decimal(10)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            student_result["total"] = total_rounded
            
            # Determine grade
            grade_idx = None
            for i, grade_entry in enumerate(grades):
                if total >= Decimal(grade_entry["from"]):
                    grade_idx = i
                    break
            
            if grade_idx is not None:
                # Check if any category is below minimum
                for category in categories:
                    cat_name = category["name"]
                    cat_minimum = category["minimum"]
                    if cat_name in category_results and category_results[cat_name] is not None:
                        if category_results[cat_name] < Decimal(cat_minimum):
                            # Lower grade by one step
                            if grade_idx < len(grades) - 1:
                                grade_idx += 1
                
                student_result["grade"] = grades[grade_idx]["grade"]
        
        # Build category output
        for category in categories:
            cat_name = category["name"]
            cat_result = category_results.get(cat_name)
            
            cat_output = {
                "name": cat_name,
                "result": None,
                "dropped": category_dropped.get(cat_name, [])
            }
            
            if cat_result is not None:
                result_rounded = int((cat_result * Decimal(10)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
                cat_output["result"] = result_rounded
            
            student_result["categories"].append(cat_output)
        
        results.append(student_result)
    
    return results
