def solve(data):
    from datetime import date
    from fractions import Fraction
    
    as_of = date.fromisoformat(data["as_of"])
    late_percent = data["late_percent"]
    categories = data["categories"]
    assignments = data["assignments"]
    grades_list = data["grades"]
    students = data["students"]
    marks_list = data["marks"]
    
    assign_order = {a["id"]: i for i, a in enumerate(assignments)}
    assigns_by_cat = {c["name"]: [] for c in categories}
    for a in assignments:
        assigns_by_cat[a["category"]].append(a)
    
    marks_by_sa = {}
    for m in marks_list:
        marks_by_sa[(m["student"], m["assignment"])] = m
    
    def round_half_up(frac):
        # Works for non-negative fractions
        floored = int(frac)
        rem = frac - floored
        if rem >= Fraction(1, 2):
            return floored + 1
        return floored
    
    result_list = []
    
    for student in students:
        student_cats = []
        valid_cat_data = []  # (weight, result_frac, minimum)
        
        for cat in categories:
            cat_name = cat["name"]
            drop = cat["drop"]
            minimum = cat["minimum"]
            cat_assigns = assigns_by_cat[cat_name]
            
            regular_marks = []  # [pts_frac, max_int, order_idx, aid]
            bonus_marks = []
            
            for a in cat_assigns:
                aid = a["id"]
                amax = a["max"]
                due = date.fromisoformat(a["due"])
                is_bonus = a["bonus"]
                
                mark = marks_by_sa.get((student, aid))
                
                if mark is not None and mark.get("excused", False):
                    continue
                
                if mark is not None:
                    submitted = date.fromisoformat(mark["submitted"])
                    raw_pts = Fraction(mark["points"])
                    if submitted > due:
                        days_late = (submitted - due).days
                        deduction = Fraction(late_percent * days_late * amax, 100)
                        max_ded = raw_pts / 2
                        deduction = min(deduction, max_ded)
                        pts = raw_pts - deduction
                    else:
                        pts = raw_pts
                else:
                    if due < as_of:
                        pts = Fraction(0)
                    else:
                        continue
                
                if is_bonus:
                    bonus_marks.append(pts)
                else:
                    regular_marks.append([pts, amax, assign_order[aid], aid])
            
            def drop_key(m):
                return (Fraction(m[0], m[1]), -m[1], m[2])
            
            sorted_reg = sorted(regular_marks, key=drop_key)
            n = len(regular_marks)
            num_drop = min(drop, n - 1) if n > 0 else 0
            
            dropped_set = {sorted_reg[i][3] for i in range(num_drop)}
            dropped_ids = [a["id"] for a in cat_assigns if a["id"] in dropped_set]
            
            kept = [m for m in regular_marks if m[3] not in dropped_set]
            
            if not kept:
                student_cats.append({"name": cat_name, "result": None, "dropped": dropped_ids})
                continue
            
            sum_pts = sum(m[0] for m in kept) + sum(bonus_marks)
            sum_max = sum(Fraction(m[1]) for m in kept)
            
            result_frac = sum_pts / sum_max
            if result_frac > 1:
                result_frac = Fraction(1)
            
            result_tenths = result_frac * 1000
            result_rounded = round_half_up(result_tenths)
            
            student_cats.append({"name": cat_name, "result": result_rounded, "dropped": dropped_ids})
            valid_cat_data.append((cat["weight"], result_frac, minimum))
        
        if not valid_cat_data:
            result_list.append({"student": student, "total": None, "grade": None, "categories": student_cats})
            continue
        
        total_weight = Fraction(sum(w for w, r, m in valid_cat_data))
        total_frac = sum(Fraction(w) * r for w, r, m in valid_cat_data) / total_weight
        
        total_tenths = total_frac * 1000
        total_rounded = round_half_up(total_tenths)
        
        total_pct = total_frac * 100
        grade_idx = None
        for i, g in enumerate(grades_list):
            if total_pct >= Fraction(g["from"]):
                grade_idx = i
                break
        
        if grade_idx is None:
            # Below last grade's from=0? Shouldn't happen since last from=0
            grade_idx = len(grades_list) - 1
        
        # Lower grade for each category below minimum
        for w, r, m in valid_cat_data:
            if r * 100 < Fraction(m):
                if grade_idx < len(grades_list) - 1:
                    grade_idx += 1
        
        grade_out = grades_list[grade_idx]["grade"]
        
        result_list.append({
            "student": student,
            "total": total_rounded,
            "grade": grade_out,
            "categories": student_cats
        })
    
    return result_list
