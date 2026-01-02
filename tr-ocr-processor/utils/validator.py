# utils/validator.py - Add this new file

import re

def validate_student_data(student: dict):
    """Validate student data and flag issues"""
    
    issues = []
    
    # 1. Check Name
    name = student.get('Name', '').strip()
    if not name or len(name) < 3:
        issues.append("Name too short or missing")
    
    # 2. Check Roll Number
    roll_no = student.get('Roll No', '').strip()
    if not roll_no:
        issues.append("Roll Number missing")
    elif not re.match(r'^\d{7,10}$', roll_no):
        issues.append("Invalid Roll Number format")
    
    # 3. Check Registration Number (CRITICAL)
    reg_no = student.get('Registration No', '').strip()
    if not reg_no:
        issues.append("❌ Registration Number MISSING")
    elif len(reg_no) < 10:
        issues.append(f"❌ Registration Number TOO SHORT ({len(reg_no)} digits)")
    elif not re.match(r'^\d{13,20}$', reg_no):
        issues.append(f"❌ Invalid Registration Number format")
    # Check for suspicious patterns (like 8888883)
    elif re.match(r'^(\d)\1+$', reg_no):  # All same digit (8888888)
        issues.append(f"⚠️ SUSPICIOUS: Registration Number has repeating pattern ({reg_no})")
    elif len(reg_no) < 15:
        issues.append(f"⚠️ WARNING: Registration Number seems short ({len(reg_no)} digits, expected 16)")
    
    # 4. Check College Number
    college_no = student.get('College No', '').strip()
    if not college_no:
        issues.append("College Number missing")
    elif not re.match(r'^[A-Z]{2}\d{2}-\d{2,3}$', college_no):
        issues.append(f"Invalid College Number format: {college_no}")
    
    # 5. Check Course
    course = student.get('Course', '').strip()
    if not course:
        issues.append("Course missing")
    
    # Return validation result
    return {
        'is_valid': len(issues) == 0,
        'issues': issues,
        'needs_manual_review': any('❌' in issue or '⚠️' in issue for issue in issues)
    }


def validate_all_students(students: list):
    """Validate all students and return results"""
    
    results = {
        'total': len(students),
        'valid': 0,
        'needs_review': 0,
        'critical_errors': 0
    }
    
    for student in students:
        validation = validate_student_data(student)
        student['validation'] = validation
        
        if validation['is_valid']:
            results['valid'] += 1
        elif validation['needs_manual_review']:
            results['needs_review'] += 1
            
        # Count critical errors
        critical_issues = [i for i in validation['issues'] if '❌' in i]
        if critical_issues:
            results['critical_errors'] += 1
    
    return students, results
