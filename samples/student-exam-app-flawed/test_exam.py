from app import compute_final_grade, duplicate_grade_summary_a


def test_grade_boundary_a():
    # Fails deliberately on flawed version because > 90 rejects 90
    assert compute_final_grade(90) == "A"


def test_grade_summary():
    result = duplicate_grade_summary_a([85, 55, 70])
    assert result["passed"] == 2
    assert result["failed"] == 1
