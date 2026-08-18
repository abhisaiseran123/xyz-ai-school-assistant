"""
Mock 'school database' -- stands in for a real School ERP system.
In a real deployment, these functions would call the actual ERP APIs
mentioned in the assessment (student-portal, parent-portal, etc.).
Everything here is in-memory and resets when the server restarts --
that's expected and fine for this assessment's scope.

Scale: 100 students, 20 teachers, 2 principals -- so Principal-level
analytics are genuinely meaningful (averaging across a real-sized
dataset), not just a single data point. Only a handful of accounts
(student1, parent1, teacher1, principal1/2) are used as login demo
accounts in the UI -- the rest exist purely to populate realistic
school-wide data.
"""
import random

random.seed(42)  # reproducible across restarts, so demo numbers stay consistent

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Ananya", "Diya", "Isha", "Aadhya", "Anaya", "Myra",
    "Sara", "Riya", "Kiara", "Aarohi",
]
LAST_NAMES = ["Sharma", "Verma", "Iyer", "Gupta", "Reddy", "Nair", "Patel", "Singh", "Rao", "Menon"]


def _random_name(seed_i: int) -> str:
    return f"{FIRST_NAMES[seed_i % len(FIRST_NAMES)]} {LAST_NAMES[(seed_i * 3) % len(LAST_NAMES)]}"


# --- Core demo accounts (used for login in the UI) ---
USERS = {
    "student1": {"user_id": "student1", "name": "Rahul", "role": "student"},
    "parent1":  {"user_id": "parent1", "name": "Mrs. Sharma", "role": "parent", "child_id": "student1"},
    "teacher1": {"user_id": "teacher1", "name": "Mr. Verma", "role": "teacher", "class_name": "10A"},
    "principal1": {"user_id": "principal1", "name": "Dr. Iyer", "role": "principal"},
    "principal2": {"user_id": "principal2", "name": "Dr. Nair", "role": "principal"},
}

ATTENDANCE = {
    "student1": {"name": "Rahul", "present_days": 82, "total_days": 90, "history": []},
}

# --- Generate 99 additional students (student2..student100) so
#     school-wide analytics reflect a realistic dataset ---
for i in range(2, 101):
    sid = f"student{i}"
    name = _random_name(i)
    total_days = 90
    present_days = random.randint(63, 90)  # realistic spread, ~70%-100% attendance
    USERS[sid] = {"user_id": sid, "name": name, "role": "student"}
    ATTENDANCE[sid] = {"name": name, "present_days": present_days, "total_days": total_days, "history": []}

# --- Generate 19 additional teacher accounts (teacher2..teacher20) ---
CLASS_NAMES = [f"{grade}{section}" for grade in range(6, 11) for section in "AB"]
TEACHER_FIRST_NAMES = ["Anil", "Sunita", "Ramesh", "Geeta", "Manoj", "Pooja", "Vikram", "Neha", "Suresh", "Kavita"]
for i in range(2, 21):
    tid = f"teacher{i}"
    name = f"{TEACHER_FIRST_NAMES[i % len(TEACHER_FIRST_NAMES)]} {LAST_NAMES[i % len(LAST_NAMES)]}"
    USERS[tid] = {"user_id": tid, "name": name, "role": "teacher", "class_name": CLASS_NAMES[i % len(CLASS_NAMES)]}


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
        "highest_attendance": max(all_percents),
        "lowest_attendance": min(all_percents),
    }