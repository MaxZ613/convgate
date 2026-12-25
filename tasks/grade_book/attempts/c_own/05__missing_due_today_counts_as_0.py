import json
from datetime import datetime
from fractions import Fraction
from typing import Any

def solve(data: dict) -> str:
    as_of = datetime.strptime(data["as_of"], "%Y-%m-%d").date()
    late_percent = data["late_percent"]
    categories_list = data["categories"]
    assignments_list = data["assignments"]
    grades_list = data["grades"]
    students_list = data["students"]
    marks_list = data["marks"]
    
    # Build lookup structures
    categories_by_name = {cat["name"]: cat for cat in categories_list}
    assignments_by_id = {asg["id"]: asg for asg in assignments_list}
    marks_by_student_assignment = {}
    for mark in marks_list:
        marks_by_student_assignment[(mark["student"], mark["assignment"])] = mark
    
    results = []
    
    for student in students_list:
        student_result = {
            "student": student,
            "total": None,
            "grade": None,
            "categories": []
        }
        
        category_results = {}
        
        for category in categories_list:
            cat_name = category["name"]
            cat_weight = category["weight"]
            cat_drop = category["drop"]
            cat_minimum = category["minimum"]
            
            # Get all assignments in this category
            assignments_in_cat = [asg for asg in assignments_list if asg["category"] == cat_name]
            
            # Collect marks for this student in this category
            marks_data = []
            for asg in assignments_in_cat:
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
                        deduction = (days_late * late_percent * asg_max) / Fraction(100)
                        deduction = min(deduction, points / 2)
                        points = points - deduction
                else:
                    # No mark entry
                    if asg_due <= as_of:
                        points = Fraction(0)
                    else:
                        continue
                
                marks_data.append({
                    "id": asg_id,
                    "points": points,
                    "max": asg_max,
                    "bonus": asg_bonus,
                    "index": assignments_list.index(asg)
                })
            
            # Separate regular and bonus marks
            regular_marks = [m for m in marks_data if not m["bonus"]]
            bonus_marks = [m for m in marks_data if m["bonus"]]
            
            # If no regular marks, category has no result
            if not regular_marks:
                student_result["categories"].append({
                    "name": cat_name,
                    "result": None,
                    "dropped": []
                })
                continue
            
            # Determine which regular marks to drop
            dropped_indices = []
            if len(regular_marks) > 1:
                # Sort for dropping: by share (ascending), then by max (descending), then by assignment index (ascending)
                sorted_for_drop = sorted(
                    regular_marks,
                    key=lambda m: (m["points"] / m["max"], -m["max"], m["index"])
                )
                num_to_drop = min(cat_drop, len(regular_marks) - 1)
                for i in range(num_to_drop):
                    dropped_indices.append(sorted_for_drop[i]["id"])
            
            dropped_indices.sort(key=lambda id: next(m["index"] for m in regular_marks if m["id"] == id))
            # Calculate category result
            kept_regular = [m for m in regular_marks if m["id"] not in dropped_indices]
            all_kept = kept_regular + bonus_marks
            
            sum_points = sum(m["points"] for m in all_kept)
            sum_max = sum(m["max"] for m in kept_regular)
            
            cat_result_percent = (sum_points / sum_max * 100) if sum_max > 0 else 0
            cat_result_percent = min(cat_result_percent, 100)
            
            category_results[cat_name] = {
                "result": cat_result_percent,
                "minimum": cat_minimum,
                "weight": cat_weight,
                "dropped": dropped_indices
            }
            
            student_result["categories"].append({
                "name": cat_name,
                "result": int((cat_result_percent * 20 + 1) // 2),
                "dropped": dropped_indices
            })
        
        # Calculate total
        categories_with_results = [cat for cat in categories_list if cat["name"] in category_results]
        
        if categories_with_results:
            weighted_sum = sum(category_results[cat["name"]]["result"] * cat["weight"] for cat in categories_with_results)
            total_weight = sum(cat["weight"] for cat in categories_with_results)
            total_percent = weighted_sum / total_weight
            
            # Determine grade
            grade = None
            for grade_entry in grades_list:
                if total_percent >= grade_entry["from"]:
                    grade = grade_entry["grade"]
                    break
            
            # Lower grade for categories below minimum
            if grade:
                grade_index = next(i for i, g in enumerate(grades_list) if g["grade"] == grade)
                for cat in categories_list:
                    if cat["name"] in category_results:
                        if category_results[cat["name"]]["result"] < cat["minimum"]:
                            if grade_index < len(grades_list) - 1:
                                grade_index += 1
                grade = grades_list[grade_index]["grade"]
            
            student_result["total"] = int((total_percent * 20 + 1) // 2)
            student_result["grade"] = grade
        
        results.append(student_result)
    
    return results
