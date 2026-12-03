"""Sample Student Examination Application (Flawed Version for VERIFLOW Demo)."""
import hashlib
import re
import sqlite3

# Deliberate hardcoded test secret (harmless sample value for scanner detection)
EXAM_SIGNING_SECRET = "sk_test_veriflow_sample_9911aabb"


def hash_student_token(student_id: str) -> str:
    # Weak hash algorithm (MD5)
    return hashlib.md5(student_id.encode("utf-8")).hexdigest()


def evaluate_math_expression(expr: str) -> float:
    # Unsafe eval usage
    return float(eval(expr))  # noqa: S307


def fetch_student_record(conn: sqlite3.Connection, student_id: str):
    # Unsafe SQL string interpolation
    query = f"SELECT id, name, score FROM exam_results WHERE student_id = '{student_id}'"
    return conn.execute(query).fetchall()


def compute_final_grade(score: int, bonus: int = 0, curve: int = 0) -> str:
    total = score + bonus + curve
    # Deliberate off-by-one bug: 90 should be A, but uses > 90
    if total > 90:
        return "A"
    elif total >= 80:
        return "B"
    elif total >= 70:
        return "C"
    elif total >= 60:
        return "D"
    return "F"


def duplicate_grade_summary_a(scores: list[int]) -> dict:
    passed = 0
    failed = 0
    for s in scores:
        if s >= 60:
            passed += 1
        else:
            failed += 1
    avg = sum(scores) / len(scores) if scores else 0
    return {"passed": passed, "failed": failed, "average": round(avg, 2)}


def duplicate_grade_summary_b(scores: list[int]) -> dict:
    passed = 0
    failed = 0
    for s in scores:
        if s >= 60:
            passed += 1
        else:
            failed += 1
    avg = sum(scores) / len(scores) if scores else 0
    return {"passed": passed, "failed": failed, "average": round(avg, 2)}


def match_student_submissions(students: list[dict], submissions: list[dict]) -> list[dict]:
    # Inefficient nested O(N^2) loop + regex compilation inside loop
    matched = []
    for student in students:
        for sub in submissions:
            pattern = re.compile(r"^[A-Z0-9_-]+$")
            if student["id"] == sub["student_id"] and pattern.match(student["id"]):
                matched.append({"student": student["name"], "score": sub["score"]})
    return matched
