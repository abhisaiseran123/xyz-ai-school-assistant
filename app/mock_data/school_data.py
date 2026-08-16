"""
Mock 'school database' -- stands in for a real School ERP system.
In a real deployment, these functions would call the actual ERP APIs
mentioned in the assessment (student-portal, parent-portal, etc.).
Everything here is in-memory and resets when the server restarts --
that's expected and fine for this assessment's scope.
"""

# --- Mock users (this is our fake "login directory") ---
USERS = {
    "student1": {"user_id": "student1", "name": "Rahul", "role": "student"},
    "parent1":  {"user_id": "parent1", "name": "Mrs. Sharma", "role": "parent", "child_id": "student1"},
    "teacher1": {"user_id": "teacher1", "name": "Mr. Verma", "role": "teacher", "class_name": "10A"},
    "principal1": {"user_id": "principal1", "name": "Dr. Iyer", "role": "principal"},
}

# --- Mock attendance records ---
ATTENDANCE = {
    "student1": {"name": "Rahul", "present_days": 82, "total_days": 90, "history": []},
}


def get_attendance_percent(student_id: str) -> float:
    record = ATTENDANCE.get(student_id)
    if not record:
        return 0.0
    return round((record["present_days"] / record["total_days"]) * 100, 1)


def mark_attendance(student_id: str, status: str) -> dict:
    """status: 'present' or 'absent'"""
    record = ATTENDANCE.get(student_id)
    if not record:
        return {"success": False, "message": f"No such student: {student_id}"}

    record["total_days"] += 1
    if status == "present":
        record["present_days"] += 1
    record["history"].append(status)

    return {
        "success": True,
        "message": f"{record['name']} marked {status} for today.",
        "new_percentage": get_attendance_percent(student_id),
    }


def get_school_wide_analytics() -> dict:
    """Aggregate stats across all students -- Principal-only data."""
    all_percents = [get_attendance_percent(sid) for sid in ATTENDANCE]
    if not all_percents:
        return {"average_attendance": 0, "total_students": 0}
    return {
        "average_attendance": round(sum(all_percents) / len(all_percents), 1),
        "total_students": len(all_percents),
    }
