import sqlite3
import pytest
from app import (
    compute_final_grade,
    evaluate_math_literal,
    fetch_student_record,
    hash_student_token,
    match_student_submissions,
    summarize_grades,
)


def test_grade_boundary_a():
    assert compute_final_grade(90) == "A"
    assert compute_final_grade(80) == "B"
    assert compute_final_grade(59) == "F"


def test_grade_input_validation():
    with pytest.raises(ValueError):
        compute_final_grade(120)


def test_grade_summary():
    result = summarize_grades([85, 55, 70])
    assert result["passed"] == 2
    assert result["failed"] == 1


def test_safe_parameterized_query():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE exam_results (id INTEGER, name TEXT, score INTEGER, student_id TEXT)")
    conn.execute("INSERT INTO exam_results VALUES (1, 'Alice', 94, 'STU-101')")
    rows = fetch_student_record(conn, "STU-101")
    assert len(rows) == 1
    assert rows[0][1] == "Alice"


def test_safe_hash_and_matching():
    token = hash_student_token("STU-101")
    assert len(token) == 64
    assert evaluate_math_literal("42") == 42.0
    matched = match_student_submissions(
        [{"id": "STU-101", "name": "Alice"}],
        [{"student_id": "STU-101", "score": 94}],
    )
    assert matched == [{"student": "Alice", "score": 94}]
