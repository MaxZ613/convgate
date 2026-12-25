import json
from fractions import Fraction
from datetime import datetime
from fractions import Fraction
from collections import defaultdict

def solve(data):
    as_of = datetime.strptime(data["as_of"], "%Y-%m-%d").date()
    late_percent = data["late_percent"]
    categories = data["categories"]
    assignments = data["assignments"]
    grades_list = data["grades"]
    students = data["students"]
    marks = data["marks"]
    
    # Build lookup structures
    category_map = {cat["name"]: cat for cat in categories}
    assignment_map = {asg["id"]: asg for asg in assignments}
    assignment_index = {asg["id"]: i for i, asg in enumerate(assignments)}
    
    # Parse marks and organize by student and assignment
    marks_by_student_assignment = {}
    for mark in marks:
        key = (mark["student"], mark["assignment"])
        marks_by_student_assignment[key] = mark
    
    results = []
    
    for student in students:
        student_result = {
            "student": student,
            "total": None,
            "grade": None,
            "categories": []
        }
        
        category_results = {}
        exact_results = {}
        dropped_by_category = {}
        
        for category in categories:
            cat_name = category["name"]
            cat_weight = category["weight"]
            cat_drop = category["drop"]
            cat_minimum = category["minimum"]
            
            # Collect marks for this category
            category_marks = []
            for asg in assignments:
                if asg["category"] != cat_name:
                    continue
                
                mark_entry = marks_by_student_assignment.get((student, asg["id"]))
                
                if mark_entry and mark_entry.get("excused"):
                    continue
                
                asg_due = datetime.strptime(asg["due"], "%Y-%m-%d").date()
                
                if mark_entry:
                    points = mark_entry["points"]
                    submitted = datetime.strptime(mark_entry["submitted"], "%Y-%m-%d").date()
                    days_late = max(0, (submitted - asg_due).days)
                    
                    deduction = Fraction(days_late * late_percent * asg["max"], 100)
                    deduction = min(deduction, Fraction(points, 2))
                    points -= deduction
                    points = max(0, points)
                else:
                    if asg_due <= as_of:
                        points = 0
                    else:
                        points = None
                
                if points is not None:
                    category_marks.append({
                        "id": asg["id"],
                        "points": points,
                        "max": asg["max"],
                        "bonus": asg["bonus"],
                        "asg_index": assignment_index[asg["id"]]
                    })
            
            # Separate regular and bonus marks
            regular_marks = [m for m in category_marks if not m["bonus"]]
            bonus_marks = [m for m in category_marks if m["bonus"]]
            
            # Calculate category result
            if regular_marks:
                # Drop lowest marks
                sorted_regular = sorted(
                    regular_marks,
                    key=lambda m: (m["points"] / m["max"], -m["max"], m["asg_index"])
                )
                
                num_to_drop = min(len(sorted_regular) - 1, len(category["drop"]) if isinstance(category["drop"], list) else category["drop"])
                kept_marks = sorted_regular[num_to_drop:]
                dropped_ids = [m["id"] for m in sorted_regular[:num_to_drop]]
                
                total_points = sum(m["points"] for m in kept_marks) + sum(m["points"] for m in bonus_marks)
                total_max = sum(m["max"] for m in kept_marks)
                
                if total_max > 0:
                    result_percent, exact_results[cat_name] = (lambda cap, shown: (min(cap, shown), min(cap, Fraction(total_points * 1000) / total_max)))(1000, (total_points * 2000 + total_max) // (2 * total_max))
                else:
                    result_percent = None
                
                category_results[cat_name] = result_percent
                dropped_by_category[cat_name] = sorted([m["id"] for m in sorted_regular[:num_to_drop]], key=lambda x: assignment_index[x])
            else:
                category_results[cat_name] = None
                dropped_by_category[cat_name] = []
        
        # Calculate total
        total = None
        if any(r is not None for r in category_results.values()):
            weighted_sum = 0
            weight_sum = 0
            for cat in categories:
                cat_name = cat["name"]
                if category_results.get(cat_name) is not None:
                    weighted_sum += exact_results[cat_name] * cat["weight"]
                    weight_sum += cat["weight"]
            
            if weight_sum > 0:
                exact_total = weighted_sum / weight_sum
                total = int((2 * weighted_sum + weight_sum) // (2 * weight_sum))
        
        # Determine grade
        grade = None
        if total is not None:
            best_grade = None
            for grade_entry in grades_list:
                if grade_entry["from"] <= (exact_total / 10):
                    best_grade = grade_entry["grade"]
                    break
            
            grade = best_grade
            
            # Check minimum thresholds
            for cat in categories:
                cat_name = cat["name"]
                if category_results.get(cat_name) is not None:
                    if (exact_results[cat_name] / 10) < cat["minimum"]:
                        # Lower grade by one step
                        grade_idx = next(i for i, g in enumerate(grades_list) if g["grade"] == grade)
                        if grade_idx < len(grades_list) - 1:
                            grade = grades_list[grade_idx + 1]["grade"]
        
        # Build category results
        for cat in categories:
            cat_name = cat["name"]
            cat_result = category_results.get(cat_name)
            dropped = dropped_by_category.get(cat_name, [])
            
            student_result["categories"].append({
                "name": cat_name,
                "result": cat_result,
                "dropped": dropped
            })
        
        student_result["total"] = total
        student_result["grade"] = grade
        results.append(student_result)
    
    return results
