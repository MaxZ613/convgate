import json
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    as_of = datetime.strptime(data["as_of"], "%Y-%m-%d").date()
    late_percent = data["late_percent"]
    categories = {cat["name"]: cat for cat in data["categories"]}
    assignments = {asg["id"]: asg for asg in data["assignments"]}
    grades_list = data["grades"]
    students = data["students"]
    marks_data = data["marks"]
    
    # Build marks per student and assignment
    marks_map = {}
    for mark in marks_data:
        key = (mark["student"], mark["assignment"])
        marks_map[key] = mark
    
    result = []
    
    for student in students:
        student_result = {
            "student": student,
            "total": None,
            "grade": None,
            "categories": []
        }
        
        # Process each category
        category_results = {}
        category_dropped = {}
        
        for cat_name, cat_info in categories.items():
            # Collect marks for this category
            cat_marks = []
            for asg in data["assignments"]:
                if asg["category"] != cat_name:
                    continue
                
                asg_id = asg["id"]
                mark_key = (student, asg_id)
                
                if mark_key in marks_map:
                    mark = marks_map[mark_key]
                    if mark["excused"]:
                        continue
                    
                    points = Decimal(mark["points"])
                    submitted = datetime.strptime(mark["submitted"], "%Y-%m-%d").date()
                    due = datetime.strptime(asg["due"], "%Y-%m-%d").date()
                    
                    # Apply late deduction
                    if submitted > due:
                        days_late = (submitted - due).days
                        deduction_percent = Decimal(days_late * late_percent)
                        deduction = Decimal(asg["max"]) * deduction_percent / 100
                        max_deduction = Decimal(asg["max"]) * Decimal("0.5")
                        deduction = min(deduction, max_deduction)
                        points = max(Decimal(0), points - deduction)
                    
                    cat_marks.append({
                        "id": asg_id,
                        "points": points,
                        "max": Decimal(asg["max"]),
                        "bonus": asg["bonus"],
                        "asg_index": data["assignments"].index(asg)
                    })
                else:
                    # Missing assignment
                    due = datetime.strptime(asg["due"], "%Y-%m-%d").date()
                    if due < as_of:
                        cat_marks.append({
                            "id": asg_id,
                            "points": Decimal(0),
                            "max": Decimal(asg["max"]),
                            "bonus": asg["bonus"],
                            "asg_index": data["assignments"].index(asg)
                        })
            
            # Separate regular and bonus marks
            regular_marks = [m for m in cat_marks if not m["bonus"]]
            bonus_marks = [m for m in cat_marks if m["bonus"]]
            
            # Drop lowest regular marks
            if regular_marks:
                drop_count = min(cat_info["drop"], len(regular_marks) - 1)
                
                # Sort for dropping: by share (ascending), then by max (descending), then by index (ascending)
                regular_marks_sorted = sorted(
                    regular_marks,
                    key=lambda m: (m["points"] / m["max"], -m["max"], m["asg_index"])
                )
                
                dropped_ids = [m["id"] for m in sorted(regular_marks_sorted[:drop_count], key=lambda m: m["asg_index"])]
                kept_regular = regular_marks_sorted[drop_count:]
                category_dropped[cat_name] = dropped_ids
                
                # Calculate category result
                total_points = sum(m["points"] for m in kept_regular) + sum(m["points"] for m in bonus_marks)
                total_max = sum(m["max"] for m in kept_regular)
                
                if total_max > 0:
                    result_percent = total_points / total_max * 100
                    result_percent = min(result_percent, Decimal(100))
                    category_results[cat_name] = result_percent
                else:
                    category_results[cat_name] = None
            else:
                category_dropped[cat_name] = []
                category_results[cat_name] = None
        
        # Build categories output
        for cat_name in categories:
            cat_result = category_results.get(cat_name)
            if cat_result is not None:
                cat_result_tenths = round_to_tenths(cat_result * 10)
            else:
                cat_result_tenths = None
            
            student_result["categories"].append({
                "name": cat_name,
                "result": cat_result_tenths,
                "dropped": category_dropped.get(cat_name, [])
            })
        
        # Calculate total and grade
        results_with_weights = [
            (category_results[cat["name"]], cat["weight"])
            for cat in data["categories"]
            if category_results[cat["name"]] is not None
        ]
        
        if results_with_weights:
            total_weighted = sum(r * Decimal(w) for r, w in results_with_weights)
            total_weight = sum(Decimal(w) for _, w in results_with_weights)
            total_percent = total_weighted / total_weight
            total_tenths = round_to_tenths(total_percent * 10)
            student_result["total"] = total_tenths
            
            # Find initial grade
            grade = None
            for grade_info in grades_list:
                if total_percent >= grade_info["from"]:
                    grade = grade_info["grade"]
                    break
            
            # Lower grade if any category is below minimum
            grade_index = next(i for i, g in enumerate(grades_list) if g["grade"] == grade)
            for cat in data["categories"]:
                if category_results[cat["name"]] is not None:
                    if category_results[cat["name"]] < cat["minimum"]:
                        grade_index = min(grade_index + 1, len(grades_list) - 1)
            
            student_result["grade"] = grades_list[grade_index]["grade"]
        
        result.append(student_result)
    
    return result

def round_to_tenths(value):
    """Round to nearest tenth, with 0.5 rounding up."""
    d = Decimal(str(value))
    return int(d.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
