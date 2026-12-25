import json
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    as_of = datetime.strptime(data["as_of"], "%Y-%m-%d").date()
    late_percent = data["late_percent"]
    categories = {cat["name"]: cat for cat in data["categories"]}
    assignments = {asgn["id"]: asgn for asgn in data["assignments"]}
    grades_list = data["grades"]
    students = data["students"]
    
    # Build marks lookup
    marks_by_student_asgn = {}
    for mark in data["marks"]:
        key = (mark["student"], mark["assignment"])
        marks_by_student_asgn[key] = mark
    
    result = []
    
    for student in students:
        student_result = {"student": student, "total": None, "grade": None, "categories": []}
        
        category_results = {}
        category_dropped = {cat_name: [] for cat_name in categories}
        
        # Process each category
        for cat_name, cat_info in categories.items():
            # Get all marks for this category
            cat_marks = []
            for asgn in data["assignments"]:
                if asgn["category"] != cat_name:
                    continue
                
                mark_key = (student, asgn["id"])
                
                if mark_key in marks_by_student_asgn:
                    mark = marks_by_student_asgn[mark_key]
                    if mark["excused"]:
                        continue
                    
                    points = Decimal(mark["points"])
                    submitted = datetime.strptime(mark["submitted"], "%Y-%m-%d").date()
                    due = datetime.strptime(asgn["due"], "%Y-%m-%d").date()
                    
                    # Apply late penalty
                    if submitted > due:
                        days_late = (submitted - due).days
                        penalty_per_day = Decimal(late_percent) * Decimal(asgn["max"]) / 100
                        total_penalty = penalty_per_day * days_late
                        max_penalty = Decimal(mark["points"]) / 2
                        penalty = min(total_penalty, max_penalty)
                        points = mark["points"] - penalty
                    
                    cat_marks.append({
                        "id": asgn["id"],
                        "points": points,
                        "max": asgn["max"],
                        "bonus": asgn["bonus"],
                        "asgn_index": data["assignments"].index(asgn)
                    })
                else:
                    # Missing work
                    due = datetime.strptime(asgn["due"], "%Y-%m-%d").date()
                    if due <= as_of:
                        cat_marks.append({
                            "id": asgn["id"],
                            "points": Decimal(0),
                            "max": asgn["max"],
                            "bonus": asgn["bonus"],
                            "asgn_index": data["assignments"].index(asgn)
                        })
            
            # Separate regular and bonus marks
            regular_marks = [m for m in cat_marks if not m["bonus"]]
            bonus_marks = [m for m in cat_marks if m["bonus"]]
            
            # Drop lowest regular marks
            if len(regular_marks) > 0:
                drop_count = min(cat_info["drop"], len(regular_marks) - 1)
                
                # Sort for dropping: by share (ascending), then by max (descending), then by assignment index
                regular_marks.sort(key=lambda m: (
                    m["points"] / m["max"],
                    -m["max"],
                    m["asgn_index"]
                ))
                
                dropped_marks = regular_marks[:drop_count]
                kept_marks = regular_marks[drop_count:] + bonus_marks
                
                category_dropped[cat_name] = [m["id"] for m in sorted(dropped_marks, key=lambda m: m["asgn_index"])]
                
                # Calculate category result
                total_points = sum(m["points"] for m in kept_marks)
                total_max = sum(m["max"] for m in regular_marks[drop_count:])
                
                if total_max > 0:
                    result_pct = (total_points / total_max) * 100
                    result_pct = min(result_pct, Decimal(100))
                    category_results[cat_name] = result_pct
        
        # Calculate total
        if category_results:
            total_weighted = Decimal(0)
            total_weight = Decimal(0)
            for cat_name, result_pct in category_results.items():
                weight = categories[cat_name]["weight"]
                total_weighted += result_pct * weight
                total_weight += weight
            
            total = total_weighted / total_weight
            total_tenths = int((total * 10).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            student_result["total"] = total_tenths
            
            # Determine grade
            grade_idx = None
            for i, grade_info in enumerate(grades_list):
                if grade_info["from"] <= total:
                    grade_idx = i
                    break
            
            if grade_idx is None:
                grade_idx = len(grades_list) - 1
            
            # Check minimums
            for cat_name in categories:
                if cat_name in category_results:
                    if category_results[cat_name] < categories[cat_name]["minimum"]:
                        if grade_idx < len(grades_list) - 1:
                            grade_idx += 1
            
            student_result["grade"] = grades_list[grade_idx]["grade"]
        
        # Build category results
        for cat_name in categories:
            cat_entry = {"name": cat_name, "result": None, "dropped": category_dropped[cat_name]}
            if cat_name in category_results:
                result_tenths = int((category_results[cat_name] * 10).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
                cat_entry["result"] = result_tenths
            student_result["categories"].append(cat_entry)
        
        result.append(student_result)
    
    return result
