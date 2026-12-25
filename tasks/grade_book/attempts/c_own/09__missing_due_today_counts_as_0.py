import json
from datetime import datetime
from fractions import Fraction

def solve(data: dict) -> str:
    as_of = datetime.strptime(data["as_of"], "%Y-%m-%d").date()
    late_percent = data["late_percent"]
    categories_list = data["categories"]
    assignments_list = data["assignments"]
    grades_list = data["grades"]
    students_list = data["students"]
    marks_list = data["marks"]
    
    # Build indices
    assignment_index = {asg["id"]: asg for asg in assignments_list}
    marks_by_student_assignment = {}
    for mark in marks_list:
        marks_by_student_assignment[(mark["student"], mark["assignment"])] = mark
    
    results = []
    
    for student in students_list:
        student_result = {"student": student, "total": None, "grade": None, "categories": []}
        
        category_results = {}
        category_dropped = {}
        exact_results = {}
        
        for category in categories_list:
            cat_name = category["name"]
            cat_drop = category["drop"]
            cat_minimum = category["minimum"]
            
            # Get all assignments in this category
            cat_assignments = [asg for asg in assignments_list if asg["category"] == cat_name]
            
            # Collect marks for this student in this category
            marks_data = []
            for asg in cat_assignments:
                asg_id = asg["id"]
                asg_max = asg["max"]
                asg_due = datetime.strptime(asg["due"], "%Y-%m-%d").date()
                asg_bonus = asg["bonus"]
                
                mark_entry = marks_by_student_assignment.get((student, asg_id))
                
                if mark_entry and mark_entry["excused"]:
                    continue
                
                if mark_entry:
                    points = Fraction(mark_entry["points"])
                    submitted = datetime.strptime(mark_entry["submitted"], "%Y-%m-%d").date()
                    
                    # Calculate late deduction
                    if submitted > asg_due:
                        days_late = (submitted - asg_due).days
                        deduction = days_late * late_percent * asg_max / Fraction(100)
                        deduction = min(deduction, points / 2)
                        points = points - deduction
                else:
                    # No entry
                    if asg_due <= as_of:
                        points = Fraction(0)
                    else:
                        continue
                
                marks_data.append({
                    "id": asg_id,
                    "points": points,
                    "max": asg_max,
                    "bonus": asg_bonus,
                    "asg_index": assignments_list.index(asg)
                })
            
            # Separate regular and bonus marks
            regular_marks = [m for m in marks_data if not m["bonus"]]
            bonus_marks = [m for m in marks_data if m["bonus"]]
            
            # Drop lowest regular marks
            if regular_marks:
                # Sort for dropping: by share (ascending), then by max (descending), then by assignment index (ascending)
                sorted_for_drop = sorted(regular_marks, 
                    key=lambda m: (m["points"] / m["max"], -m["max"], m["asg_index"]))
                
                num_to_drop = min(cat_drop, len(regular_marks) - 1)
                kept_regular = sorted_for_drop[num_to_drop:]
                dropped_ids = [m["id"] for m in sorted(sorted_for_drop[:num_to_drop], key=lambda m: m["asg_index"])]
                
                # Calculate category result
                total_points = sum(m["points"] for m in kept_regular) + sum(m["points"] for m in bonus_marks)
                total_max = sum(m["max"] for m in kept_regular)
                
                if total_max > 0:
                    result_percent = min(100, (total_points / total_max) * 100)
                    # Convert to tenths
                    result_tenths = int((result_percent * 20 + 1) // 2)
                    category_results[cat_name] = result_tenths
                    exact_results[cat_name] = result_percent
                    category_dropped[cat_name] = dropped_ids
                else:
                    category_results[cat_name] = None
                    category_dropped[cat_name] = []
            else:
                # No regular marks, no result
                category_results[cat_name] = None
                category_dropped[cat_name] = []
        
        # Build category output
        for category in categories_list:
            cat_name = category["name"]
            result = category_results.get(cat_name)
            dropped = category_dropped.get(cat_name, [])
            student_result["categories"].append({
                "name": cat_name,
                "result": result,
                "dropped": dropped
            })
        
        # Calculate total and grade
        results_with_weights = []
        for category in categories_list:
            cat_name = category["name"]
            cat_weight = category["weight"]
            result = category_results.get(cat_name)
            if result is not None:
                results_with_weights.append((exact_results[cat_name], cat_weight))
        
        if results_with_weights:
            total_percent = sum(r * w for r, w in results_with_weights) / sum(w for _, w in results_with_weights)
            total_tenths = int((total_percent * 20 + 1) // 2)
            student_result["total"] = total_tenths
            
            # Find grade
            current_grade_idx = 0
            for i, grade_entry in enumerate(grades_list):
                if grade_entry["from"] <= total_percent:
                    current_grade_idx = i
                    break
            
            # Check minimums
            for category in categories_list:
                cat_name = category["name"]
                cat_minimum = category["minimum"]
                result = category_results.get(cat_name)
                if result is not None and exact_results[cat_name] < cat_minimum:
                    current_grade_idx = min(current_grade_idx + 1, len(grades_list) - 1)
            
            student_result["grade"] = grades_list[current_grade_idx]["grade"]
        
        results.append(student_result)
    
    return results
