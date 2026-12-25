import json
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    as_of = datetime.strptime(data["as_of"], "%Y-%m-%d").date()
    late_percent = data["late_percent"]
    categories_list = data["categories"]
    assignments_list = data["assignments"]
    grades_list = data["grades"]
    students_list = data["students"]
    marks_list = data["marks"]
    
    # Build lookup structures
    assignments_by_id = {a["id"]: a for a in assignments_list}
    assignments_by_category = {}
    for cat in categories_list:
        assignments_by_category[cat["name"]] = []
    for a in assignments_list:
        assignments_by_category[a["category"]].append(a)
    
    marks_by_student_assignment = {}
    for mark in marks_list:
        marks_by_student_assignment[(mark["student"], mark["assignment"])] = mark
    
    results = []
    
    for student in students_list:
        student_result = {"student": student, "categories": []}
        
        category_results = {}
        
        for category in categories_list:
            cat_name = category["name"]
            assignments_in_cat = assignments_by_category[cat_name]
            
            # Collect marks for this student in this category
            marks_in_category = []
            
            for assignment in assignments_in_cat:
                assign_id = assignment["id"]
                mark_key = (student, assign_id)
                
                if mark_key in marks_by_student_assignment:
                    mark = marks_by_student_assignment[mark_key]
                    if mark["excused"]:
                        continue
                    
                    points = Decimal(mark["points"])
                    submitted = datetime.strptime(mark["submitted"], "%Y-%m-%d").date()
                    due = datetime.strptime(assignment["due"], "%Y-%m-%d").date()
                    
                    # Apply late deduction
                    if submitted > due:
                        days_late = (submitted - due).days
                        deduction_percent = Decimal(days_late * late_percent)
                        deduction = Decimal(assignment["max"]) * deduction_percent / 100
                        # Deduction never more than half of points given
                        max_deduction = points / 2
                        deduction = min(deduction, max_deduction)
                        points -= deduction
                    
                    marks_in_category.append({
                        "assignment": assignment,
                        "points": points,
                        "index": assignments_list.index(assignment)
                    })
                else:
                    # Missing work
                    due = datetime.strptime(assignment["due"], "%Y-%m-%d").date()
                    if due <= as_of:
                        marks_in_category.append({
                            "assignment": assignment,
                            "points": Decimal(0),
                            "index": assignments_list.index(assignment)
                        })
            
            # Separate regular and bonus marks
            regular_marks = [m for m in marks_in_category if not m["assignment"]["bonus"]]
            bonus_marks = [m for m in marks_in_category if m["assignment"]["bonus"]]
            
            if not regular_marks:
                # No result for this category
                category_results[cat_name] = None
                student_result["categories"].append({
                    "name": cat_name,
                    "result": None,
                    "dropped": []
                })
                continue
            
            # Determine which regular marks to drop
            drop_count = min(category["drop"], len(regular_marks) - 1)
            
            # Sort by: points/max (ascending), then max (descending), then assignment order
            regular_marks.sort(key=lambda m: (
                m["points"] / Decimal(m["assignment"]["max"]),
                -Decimal(m["assignment"]["max"]),
                m["index"]
            ))
            
            dropped_marks = regular_marks[:drop_count]
            kept_marks = regular_marks[drop_count:]
            
            # Calculate category result
            total_points = sum(m["points"] for m in kept_marks) + sum(m["points"] for m in bonus_marks)
            total_max = sum(Decimal(m["assignment"]["max"]) for m in kept_marks)
            
            if total_max > 0:
                result = total_points / total_max * 100
                result = min(result, Decimal(100))
                category_results[cat_name] = result
            else:
                category_results[cat_name] = None
            
            dropped_ids = [m["assignment"]["id"] for m in sorted(dropped_marks, key=lambda m: m["index"])]
            student_result["categories"].append({
                "name": cat_name,
                "result": round_to_tenth(category_results[cat_name]) if category_results[cat_name] is not None else None,
                "dropped": dropped_ids
            })
        
        # Calculate total
        weighted_sum = Decimal(0)
        weight_sum = Decimal(0)
        
        for category in categories_list:
            if category_results[category["name"]] is not None:
                weighted_sum += category_results[category["name"]] * Decimal(category["weight"])
                weight_sum += Decimal(category["weight"])
        
        if weight_sum > 0:
            total = weighted_sum / weight_sum
        else:
            total = None
        
        student_result["total"] = round_to_tenth(total) if total is not None else None
        
        # Determine grade
        if total is not None:
            grade = None
            for grade_entry in grades_list:
                if total >= Decimal(grade_entry["from"]):
                    grade = grade_entry["grade"]
                    break
            
            # Lower grade if any category below minimum
            if grade is not None:
                grade_index = next(i for i, g in enumerate(grades_list) if g["grade"] == grade)
                
                for category in categories_list:
                    if category_results[category["name"]] is not None:
                        if category_results[category["name"]] < Decimal(category["minimum"]):
                            grade_index = min(grade_index + 1, len(grades_list) - 1)
                
                grade = grades_list[grade_index]["grade"]
        else:
            grade = None
        
        student_result["grade"] = grade
        results.append(student_result)
    
    return results

def round_to_tenth(value):
    if value is None:
        return None
    # Convert to tenths (multiply by 10), round, return as integer
    tenths = (value * 10).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(tenths)
