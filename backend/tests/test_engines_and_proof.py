"""End-to-end tests for all 6 engines, Proof Engine comparison, recommendations, assistant, and reports."""


def test_full_flawed_to_fixed_verification_workflow(client):
    auth = client.post(
        "/api/auth/register",
        json={"email": "lead@example.com", "password": "StrongPassword123!", "display_name": "Tech Lead"},
    ).json()
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    # 1. Create Student Exam project
    proj = client.post(
        "/api/projects",
        headers=headers,
        json={
            "name": "Student Examination Portal",
            "description": "Online student examination application with automated grading, score calculation, and accessible forms.",
            "intended_users": "University students and professors",
            "tech_stack": ["Python", "SQLite", "HTML", "Pytest"],
        },
    ).json()
    pid = proj["id"]
    assert proj["detected_category"] == "student_examination"

    # 2. Add requirements
    for req in [
        {
            "title": "Accurate Exam Grade Boundary Calculation",
            "description": "Scores >= 90 receive grade A.",
            "req_type": "functional",
            "priority": "critical",
            "expected_behavior": "Pytest boundary test passes for score 90.",
            "linked_engines": ["testing"],
        },
        {
            "title": "Protect Student Data & Secrets",
            "description": "No hardcoded secrets, SQL injection, or eval() execution.",
            "req_type": "non_functional",
            "priority": "critical",
            "expected_behavior": "Security checks pass with zero critical issues.",
            "linked_engines": ["security"],
        },
        {
            "title": "Accessible Exam Submission UI",
            "description": "Labels, alt text, semantic button, and AA contrast.",
            "req_type": "non_functional",
            "priority": "high",
            "expected_behavior": "Accessibility checks pass.",
            "linked_engines": ["accessibility"],
        },
    ]:
        assert client.post(f"/api/projects/{pid}/requirements", headers=headers, json=req).status_code == 201

    # 3. Load FLAWED sample and run verification #1
    assert client.post(f"/api/projects/{pid}/load-sample/flawed", headers=headers).status_code == 200
    run1 = client.post(
        f"/api/projects/{pid}/verify?sync=true",
        headers=headers,
        json={"engines": ["code_quality", "security", "efficiency", "testing", "accessibility", "alignment"], "run_label": "Run #1 Flawed"},
    ).json()
    assert run1["state"] == "completed"
    assert run1["failed_checks"] > 0
    assert run1["requirement_coverage_pct"] == 0.0

    # Verify secret redaction in evidence records
    ev1 = client.get(f"/api/projects/{pid}/runs/{run1['id']}/evidence", headers=headers).json()
    assert all("sk_test_veriflow_sample_9911aabb" not in item["actual_result"] for item in ev1)
    assert any("sk_t****aabb" in item["actual_result"] for item in ev1)

    # Verify explainable recommendations generated
    recs1 = client.get(f"/api/projects/{pid}/recommendations?run_id={run1['id']}", headers=headers).json()
    assert len(recs1) > 0
    assert recs1[0]["priority_rank"] == 1
    assert "Ranked by:" in recs1[0]["priority_rationale"]

    # 4. Load FIXED sample and run verification #2
    assert client.post(f"/api/projects/{pid}/load-sample/fixed", headers=headers).status_code == 200
    run2 = client.post(
        f"/api/projects/{pid}/verify?sync=true",
        headers=headers,
        json={"engines": ["code_quality", "security", "efficiency", "testing", "accessibility", "alignment"], "run_label": "Run #2 Fixed"},
    ).json()
    assert run2["state"] == "completed"
    assert run2["failed_checks"] == 0
    assert run2["requirement_coverage_pct"] == 100.0
    assert run2["passed_checks"] > run1["passed_checks"]

    # 5. Compare Run #1 vs Run #2 in Proof Engine
    comp = client.get(
        f"/api/projects/{pid}/compare?baseline_run_id={run1['id']}&current_run_id={run2['id']}",
        headers=headers,
    ).json()
    assert comp["deltas"]["fixed_checks"] > 0
    assert comp["deltas"]["coverage_delta_pct"] == 100.0

    # 6. Context-aware assistant check
    msgs = client.post(
        f"/api/projects/{pid}/assistant/messages",
        headers=headers,
        json={"message": "Compare previous and current verification results."},
    ).json()
    assert len(msgs) == 2
    assert "Local Context-Aware Rules Engine" in msgs[1]["content"]
    assert "Run #2 Fixed" in msgs[1]["content"]

    # 7. Export Markdown & JSON reports
    rep = client.post(
        f"/api/projects/{pid}/reports",
        headers=headers,
        json={"run_id": run2["id"], "format": "markdown"},
    ).json()
    assert "VERIFLOW" in rep["content"]
    assert "Requirement Coverage: **100.0%**" in rep["content"]
