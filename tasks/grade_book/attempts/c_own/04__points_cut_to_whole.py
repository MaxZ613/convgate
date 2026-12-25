import json
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    as_of = datetime.strptime(data['as_of'], '%Y-%m-%d').date()
    late_percent = data['late_percent']
    categories_info = {cat['name']: cat for cat in data['categories']}
    assignments_info = {asg['id']: asg for asg in data['assignments']}
    grades_list = data['grades']
    students = data['students']
    
    # Build marks dictionary: {student: {assignment: points}}
    marks_dict = {}
    for mark in data['marks']:
        student = mark['student']
        assignment = mark['assignment']
        if student not in marks_dict:
            marks_dict[student] = {}
        
        if mark['excused']:
            marks_dict[student][assignment] = None
        else:
            points = mark['points']
            submitted = datetime.strptime(mark['submitted'], '%Y-%m-%d').date()
            due = datetime.strptime(assignments_info[assignment]['due'], '%Y-%m-%d').date()
            
            # Calculate late deduction
            if submitted > due:
                days_late = (submitted - due).days
                max_points = assignments_info[assignment]['max']
                deduction = Decimal(days_late * late_percent * max_points) / Decimal(100)
                deduction = min(deduction, Decimal(points) / Decimal(2))
                points = int(Decimal(points) - deduction)
            
            marks_dict[student][assignment] = points
    
    result = []
    
    for student in students:
        student_marks = marks_dict.get(student, {})
        
        # Process each category
        category_results = []
        exact_results = {}
        for category in data['categories']:
            cat_name = category['name']
            cat_weight = category['weight']
            cat_drop = category['drop']
            cat_minimum = category['minimum']
            
            # Get assignments in this category
            cat_assignments = [asg for asg in data['assignments'] if asg['category'] == cat_name]
            
            # Separate regular and bonus assignments
            regular_assignments = [asg for asg in cat_assignments if not asg['bonus']]
            bonus_assignments = [asg for asg in cat_assignments if asg['bonus']]
            
            # Collect marks for regular assignments
            regular_marks = []
            for asg in regular_assignments:
                asg_id = asg['id']
                due_date = datetime.strptime(asg['due'], '%Y-%m-%d').date()
                
                if asg_id in student_marks:
                    if student_marks[asg_id] is not None:
                        points = student_marks[asg_id]
                        regular_marks.append((points, asg['max'], asg_id, asg))
                elif due_date < as_of:
                    # Missing work, counts as 0
                    regular_marks.append((0, asg['max'], asg_id, asg))
            
            # If no regular marks, category has no result
            if not regular_marks:
                category_results.append({'name': cat_name, 'result': None, 'dropped': []})
                continue
            
            # Sort for dropping: by share (ascending), then by max (descending), then by assignment order
            asg_order = {asg['id']: i for i, asg in enumerate(data['assignments'])}
            regular_marks.sort(key=lambda x: (
                Decimal(x[0]) / Decimal(x[1]),
                -x[1],
                asg_order[x[2]]
            ))
            
            # Determine how many to drop
            num_to_drop = min(cat_drop, len(regular_marks) - 1)
            dropped_ids = sorted((regular_marks[i][2] for i in range(num_to_drop)), key=asg_order.get)
            kept_regular = regular_marks[num_to_drop:]
            
            # Collect bonus marks
            bonus_marks = []
            for asg in bonus_assignments:
                asg_id = asg['id']
                if asg_id in student_marks and student_marks[asg_id] is not None:
                    bonus_marks.append((student_marks[asg_id], asg['max'], asg_id))
            
            # Calculate category result
            total_points = sum(m[0] for m in kept_regular) + sum(m[0] for m in bonus_marks)
            total_max = sum(m[1] for m in kept_regular)
            
            if total_max > 0:
                result_percent = Decimal(total_points) / Decimal(total_max) * Decimal(100)
                result_percent = min(result_percent, Decimal(100))
                result_tenths = round_half_up(result_percent * Decimal(10))
                exact_results[len(category_results)] = result_percent
            else:
                result_tenths = None
            
            category_results.append({
                'name': cat_name,
                'result': int(result_tenths) if result_tenths is not None else None,
                'dropped': dropped_ids
            })
        
        # Calculate total and grade
        weighted_sum = Decimal(0)
        total_weight = Decimal(0)
        
        for i, cat_result in enumerate(category_results):
            if cat_result['result'] is not None:
                weight = data['categories'][i]['weight']
                result_value = exact_results[i]
                weighted_sum += result_value * Decimal(weight)
                total_weight += Decimal(weight)
        
        if total_weight > 0:
            total = round_half_up(weighted_sum / total_weight * Decimal(10))
            total_int = int(total)
            
            # Find initial grade
            grade = None
            for grade_entry in grades_list:
                if weighted_sum / total_weight >= grade_entry['from']:
                    grade = grade_entry['grade']
                    break
            
            # Check category minimums
            for i, cat_result in enumerate(category_results):
                if cat_result['result'] is not None:
                    minimum = data['categories'][i]['minimum']
                    if exact_results[i] < minimum:
                        # Lower grade by one step
                        current_idx = next(j for j, g in enumerate(grades_list) if g['grade'] == grade)
                        if current_idx < len(grades_list) - 1:
                            grade = grades_list[current_idx + 1]['grade']
        else:
            total_int = None
            grade = None
        
        result.append({
            'student': student,
            'total': total_int,
            'grade': grade,
            'categories': category_results
        })
    
    return result

def round_half_up(value):
    return int(value.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
