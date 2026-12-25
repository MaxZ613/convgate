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
    
    # Build lookup dictionaries
    assignment_map = {a["id"]: a for a in assignments}
    category_map = {c["name"]: c for c in categories}
    marks_by_student_assignment = {}
    for mark in marks:
        marks_by_student_assignment[(mark["student"], mark["assignment"])] = mark
    
    results = []
    
    for student in students:
        student_result = {"student": student, "total": None, "grade": None, "categories": []}
        
        category_results = {}
        category_dropped = {}
        
        for category in categories:
            cat_name = category["name"]
            cat_weight = category["weight"]
            cat_drop = category["drop"]
            cat_minimum = category["minimum"]
            
            # Get all marks for this student in this category
            cat_assignments = [a for a in assignments if a["category"] == cat_name]
            cat_marks = []
            
            for assign in cat_assignments:
                assign_id = assign["id"]
                assign_max = assign["max"]
                assign_due = datetime.strptime(assign["due"], "%Y-%m-%d").date()
                is_bonus = assign["bonus"]
                
                mark_entry = marks_by_student_assignment.get((student, assign_id))
                
                if mark_entry and mark_entry["excused"]:
                    continue
                
                if mark_entry:
                    points = mark_entry["points"]
                    submitted = datetime.strptime(mark_entry["submitted"], "%Y-%m-%d").date()
                    
                    # Apply late penalty
                    if submitted > assign_due:
                        days_late = (submitted - assign_due).days
                        deduction = Decimal(assign_max) * Decimal(late_percent) * Decimal(days_late) / Decimal(100)
                        max_deduction = Decimal(points) / Decimal(2)
                        deduction = min(deduction, max_deduction)
                        points = int(Decimal(points) - deduction)
                else:
                    # Missing work
                    if assign_due < as_of:
                        points = 0
                    else:
                        continue
                
                cat_marks.append({
                    "id": assign_id,
                    "points": points,
                    "max": assign_max,
                    "is_bonus": is_bonus,
                    "index": assignments.index(assign)
                })
            
            # Separate regular and bonus marks
            regular_marks = [m for m in cat_marks if not m["is_bonus"]]
            bonus_marks = [m for m in cat_marks if m["is_bonus"]]
            
            if not regular_marks:
                category_results[cat_name] = None
                category_dropped[cat_name] = []
                continue
            
            # Sort regular marks for dropping
            def mark_sort_key(m):
                share = Decimal(m["points"]) / Decimal(m["max"])
                return (share, -m["max"], m["index"])
            
            regular_marks.sort(key=mark_sort_key)
            
            # Drop marks
            num_to_drop = min(cat_drop, len(regular_marks) - 1)
            dropped_marks = regular_marks[:num_to_drop]
            kept_regular = regular_marks[num_to_drop:]
            
            category_dropped[cat_name] = [m["id"] for m in sorted(dropped_marks, key=lambda m: m["index"])]
            
            # Calculate category result
            total_points = sum(m["points"] for m in kept_regular) + sum(m["points"] for m in bonus_marks)
            total_max = sum(m["max"] for m in kept_regular)
            
            if total_max > 0:
                result = Decimal(total_points) * Decimal(100) / Decimal(total_max)
                result = min(result, Decimal(100))
                category_results[cat_name] = result
            else:
                category_results[cat_name] = None
        
        # Build category output
        for category in categories:
            cat_name = category["name"]
            result = category_results.get(cat_name)
            result_int = None if result is None else int((result * Decimal(10)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
            dropped = category_dropped.get(cat_name, [])
            
            student_result["categories"].append({
                "name": cat_name,
                "result": result_int,
                "dropped": dropped
            })
        
        # Calculate total
        weighted_sum = Decimal(0)
        weight_sum = Decimal(0)
        
        for category in categories:
            cat_name = category["name"]
            if category_results[cat_name] is not None:
                weighted_sum += category_results[cat_name] * Decimal(category["weight"])
                weight_sum += Decimal(category["weight"])
        
        if weight_sum > 0:
            total = weighted_sum / weight_sum
            total_int = int((total * Decimal(10)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
            student_result["total"] = total_int
            
            # Find grade
            best_grade = None
            for grade in grades:
                if total >= Decimal(grade["from"]):
                    best_grade = grade["grade"]
                    break
            
            # Check minimums
            if best_grade is not None:
                grade_index = next(i for i, g in enumerate(grades) if g["grade"] == best_grade)
                
                for category in categories:
                    cat_name = category["name"]
                    cat_min = category["minimum"]
                    if category_results[cat_name] is not None and category_results[cat_name] < Decimal(cat_min):
                        grade_index = min(grade_index + 1, len(grades) - 1)
                
                student_result["grade"] = grades[grade_index]["grade"]
        
        results.append(student_result)
    
    return results
