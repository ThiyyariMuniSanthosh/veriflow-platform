"""Sample Student Examination Application (Corrected Version for VERIFLOW Demo)."""
import ast
import hashlib
import os
import re
import sqlite3

STUDENT_ID_PATTERN = re.compile(r"^[A-Z0-9_-]+$")


def get_signing_secret() -> str:
    """Read signing secret from environment rather than hardcoding."""
    return os.environ.get("EXAM_SIGNING_SECRET", "")


def hash_student_token(student_id: str) -> str:
    """Generate a SHA-256 hash for student token lookup."""
    return hashlib.sha256(student_id.encode("utf-8")).hexdigest()


def evaluate_math_literal(expr: str) -> float:
    """Safely parse numeric literals without arbitrary eval execution."""
    value = ast.literal_eval(expr)
    if not isinstance(value, (int, float)):
        raise ValueError("Only numeric literals are allowed")
    return float(value)


def fetch_student_record(conn: sqlite3.Connection, student_id: str) -> list[tuple]:
    """Use parameterized SQL query to prevent SQL injection."""
    if not STUDENT_ID_PATTERN.match(student_id):
        raise ValueError("Invalid student ID format")
    return conn.execute(
        "SELECT id, name, score FROM exam_results WHERE student_id = ?",
        (student_id,),
    ).fetchall()


GRADE_BANDS = ((90, "A"), (80, "B"), (70, "C"), (60, "D"))


def compute_final_grade(score: int, bonus: int = 0, curve: int = 0) -> str:
    """Compute letter grade with validated boundary conditions."""
    if not (0 <= score <= 100):
        raise ValueError("Score must be between 0 and 100")
    total = score + bonus + curve
    for cutoff, letter in GRADE_BANDS:
        if total >= cutoff:
            return letter
    return "F"


def summarize_grades(scores: list[int]) -> dict:
    """Summarize pass/fail counts and average score cleanly."""
    passed = sum(1 for s in scores if s >= 60)
    failed = len(scores) - passed
    avg = sum(scores) / len(scores) if scores else 0.0
    return {"passed": passed, "failed": failed, "average": round(avg, 2)}


def match_student_submissions(students: list[dict], submissions: list[dict]) -> list[dict]:
    """Match student submissions in O(N + M) time using a dictionary index."""
    sub_by_id = {sub["student_id"]: sub for sub in submissions}
    matched = []
    for student in students:
        sid = student["id"]
        if STUDENT_ID_PATTERN.match(sid) and sid in sub_by_id:
            matched.append({"student": student["name"], "score": sub_by_id[sid]["score"]})
    return matched
