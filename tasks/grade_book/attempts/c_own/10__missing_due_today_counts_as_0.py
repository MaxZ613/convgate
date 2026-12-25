import json
from datetime import datetime
from fractions import Fraction
from typing import Any

def solve(data: dict) -> str:
    as_of = datetime.strptime(data["as_of"], "%Y-%m-%d").date()
    late_percent = data["late_percent"]
    categories = data["categories"]
    assignments = data["assignments"]
    grades = data["grades"]
    students = data["students"]
    marks = data["marks"]
    
    # Build lookup structures
    assignment_by_id = {a["id"]: a for a in assignments}
    marks_by_student_assignment = {}
    for mark in marks:
        marks_by_student_assignment[(mark["student"], mark["assignment"])] = mark
    
    result_list = []
    
    for student in students:
        student_result = {"student": student, "categories": []}
        
        # Process each category
        category_results = {}
        category_dropped = {}
        
        for category in categories:
            cat_name = category["name"]
            cat_weight = category["weight"]
            cat_drop = category["drop"]
            cat_minimum = category["minimum"]
            
            # Get all assignments in this category
            cat_assignments = [a for a in assignments if a["category"] == cat_name]
            
            # Separate regular and bonus assignments
            regular_assignments = [a for a in cat_assignments if not a["bonus"]]
            bonus_assignments = [a for a in cat_assignments if a["bonus"]]
            
            # Calculate marks for each assignment
            regular_marks_info = []  # (points, max, share, assignment_index, assignment)
            bonus_points = 0
            bonus_max = 0
            
            for assignment in cat_assignments:
                ass_id = assignment["id"]
                ass_max = assignment["max"]
                ass_due = datetime.strptime(assignment["due"], "%Y-%m-%d").date()
                is_bonus = assignment["bonus"]
                ass_index = assignments.index(assignment)
                
                # Check if student has a mark for this assignment
                mark_key = (student, ass_id)
                if mark_key in marks_by_student_assignment:
                    mark = marks_by_student_assignment[mark_key]
                    if mark["excused"]:
                        continue
                    points = Fraction(mark["points"])
                    submitted = datetime.strptime(mark["submitted"], "%Y-%m-%d").date()
                    
                    # Apply late penalty
                    if submitted > ass_due:
                        days_late = (submitted - ass_due).days
                        deduction = Fraction(days_late * late_percent, 100) * ass_max
                        deduction = min(deduction, points / 2)
                        points -= deduction
                else:
                    # No mark entry
                    if ass_due <= as_of:
                        points = Fraction(0)
                    else:
                        # Assignment not yet due, skip it
                        continue
                
                if is_bonus:
                    bonus_points += points
                    bonus_max += ass_max
                else:
                    share = points / ass_max
                    regular_marks_info.append((points, ass_max, share, ass_index, assignment))
            
            # Determine which regular marks to drop
            dropped_ids = []
            if regular_marks_info:
                # Sort by: share (ascending), then max (descending), then assignment index (ascending)
                sorted_marks = sorted(regular_marks_info, key=lambda x: (x[2], -x[1], x[3]))
                
                # Drop the lowest, but keep at least one
                num_to_drop = min(cat_drop, len(sorted_marks) - 1)
                for mark in sorted(sorted_marks[:num_to_drop], key=lambda x: x[3]):
                    dropped_ids.append(mark[4]["id"])
                
                # Keep marks that weren't dropped
                kept_marks = sorted_marks[num_to_drop:]
                
                # Calculate category result
                total_points = sum(m[0] for m in kept_marks) + bonus_points
                total_max = sum(m[1] for m in kept_marks)
                
                if total_max > 0:
                    result = (total_points / total_max) * 100
                    result = min(result, 100)
                    category_results[cat_name] = result
                else:
                    category_results[cat_name] = None
            else:
                category_results[cat_name] = None
            
            category_dropped[cat_name] = dropped_ids
            
            # Add to result
            result_tenths = None
            if category_results[cat_name] is not None:
                result_tenths = int((category_results[cat_name] * 20 + 1) // 2)
            
            student_result["categories"].append({
                "name": cat_name,
                "result": result_tenths,
                "dropped": dropped_ids
            })
        
        # Calculate total and grade
        total_result = None
        grade = None
        
        # Calculate total as weighted average
        results_with_weight = [(category_results[c["name"]], c["weight"]) 
                               for c in categories if category_results[c["name"]] is not None]
        
        if results_with_weight:
            total_weighted = sum(r * w for r, w in results_with_weight)
            total_weight = sum(w for r, w in results_with_weight)
            total_result = total_weighted / total_weight
            
            # Find base grade
            grade = None
            for grade_info in grades:
                if total_result >= grade_info["from"]:
                    grade = grade_info["grade"]
                    break
            
            # Lower grade for categories below minimum
            grade_index = next(i for i, g in enumerate(grades) if g["grade"] == grade)
            for category in categories:
                cat_name = category["name"]
                cat_result = category_results[cat_name]
                cat_minimum = category["minimum"]
                if cat_result is not None and cat_result < cat_minimum:
                    # Lower grade by one step
                    if grade_index < len(grades) - 1:
                        grade_index += 1
                        grade = grades[grade_index]["grade"]
        
        student_result["total"] = int((total_result * 20 + 1) // 2) if total_result is not None else None
        student_result["grade"] = grade
        result_list.append(student_result)
    
    return result_list
