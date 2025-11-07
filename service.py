def assign_grade(marks):
    if marks >= 90:
        return "A"
    elif marks >= 75:
        return "B"
    elif marks >= 50:
        return "C"
    else:
        return "Fail"

# Sort by total marks (descending)
def sort_students(students):
    return sorted(students, key=lambda s: sum(sub.marks for sub in s.subjects), reverse=True)

# Search by name or roll_no
def search_students(students, keyword):
    keyword = keyword.lower()
    return [s for s in students if keyword in s.name.lower() or keyword in s.roll_no.lower()]
