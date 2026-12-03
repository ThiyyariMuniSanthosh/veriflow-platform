"""Proof Engine service — run comparison, evidence linking, and verifiable report generation."""
import html
import json
import uuid
from typing import Any, Dict, List

from app.services.firebase_service import utc_now_iso


def annotate_previous_evidence(
    current_evidence: List[Dict[str, Any]],
    previous_evidence: List[Dict[str, Any]],
    previous_run_id: str,
) -> List[Dict[str, Any]]:
    """Attach previous run status to matching check names for Proof Engine traceability."""
    prev_map = {(e["category"], e["check_name"]): e["status"] for e in previous_evidence}
    for ev in current_evidence:
        key = (ev["category"], ev["check_name"])
        if key in prev_map:
            ev["previous_status"] = prev_map[key]
            ev["previous_run_id"] = previous_run_id
    return current_evidence


def compare_runs(
    project_id: str,
    baseline_run: Dict[str, Any],
    current_run: Dict[str, Any],
    baseline_evidence: List[Dict[str, Any]],
    current_evidence: List[Dict[str, Any]],
) -> Dict[str, Any]:
    base_map = {(e["category"], e["check_name"]): e for e in baseline_evidence}
    curr_map = {(e["category"], e["check_name"]): e for e in current_evidence}

    all_keys = sorted(set(base_map.keys()) | set(curr_map.keys()))
    diffs: List[Dict[str, Any]] = []
    fixed_count = 0
    regressed_count = 0

    for cat, name in all_keys:
        b = base_map.get((cat, name))
        c = curr_map.get((cat, name))
        b_status = b["status"] if b else "NONE"
        c_status = c["status"] if c else "REMOVED"

        if b_status in {"FAIL", "ERROR"} and c_status == "PASS":
            outcome = "fixed"
            fixed_count += 1
        elif b_status == "PASS" and c_status in {"FAIL", "ERROR"}:
            outcome = "regressed"
            regressed_count += 1
        elif b_status == "NONE":
            outcome = "new"
        elif c_status == "REMOVED":
            outcome = "removed"
        elif c_status == b_status:
            outcome = f"unchanged_{c_status.lower()}"
        else:
            outcome = "changed"

        diffs.append(
            {
                "category": cat,
                "check_name": name,
                "baseline_status": b_status,
                "current_status": c_status,
                "outcome": outcome,
                "baseline_actual": b["actual_result"] if b else None,
                "current_actual": c["actual_result"] if c else None,
                "evidence_id": c["id"] if c else (b["id"] if b else None),
            }
        )

    deltas = {
        "passed_delta": current_run["passed_checks"] - baseline_run["passed_checks"],
        "failed_delta": current_run["failed_checks"] - baseline_run["failed_checks"],
        "skipped_delta": current_run["skipped_checks"] - baseline_run["skipped_checks"],
        "coverage_delta_pct": round(
            current_run["requirement_coverage_pct"] - baseline_run["requirement_coverage_pct"], 1
        ),
        "duration_delta_ms": round(
            current_run["total_duration_ms"] - baseline_run["total_duration_ms"], 2
        ),
        "fixed_checks": fixed_count,
        "regressed_checks": regressed_count,
    }
    return {
        "project_id": project_id,
        "baseline_run": baseline_run,
        "current_run": current_run,
        "deltas": deltas,
        "check_diffs": diffs,
    }


def generate_report_record(
    project: Dict[str, Any],
    run: Dict[str, Any],
    results: List[Dict[str, Any]],
    evidence: List[Dict[str, Any]],
    recommendations: List[Dict[str, Any]],
    requirements: List[Dict[str, Any]],
    report_format: str,
    title: str,
    challenge_vertical: str,
) -> Dict[str, Any]:
    now = utc_now_iso()
    summary = {
        "project_name": project["name"],
        "run_id": run["id"],
        "run_label": run["run_label"],
        "state": run["state"],
        "passed_checks": run["passed_checks"],
        "failed_checks": run["failed_checks"],
        "skipped_checks": run["skipped_checks"],
        "error_checks": run["error_checks"],
        "requirement_coverage_pct": run["requirement_coverage_pct"],
        "total_evidence_records": len(evidence),
        "open_recommendations": len(recommendations),
        "challenge_vertical": challenge_vertical,
    }

    if report_format == "json":
        payload = {
            "platform": "VERIFLOW — Don't Just Build Software. Prove It Works.",
            "challenge_vertical": challenge_vertical,
            "generated_at": now,
            "project": {
                "id": project["id"],
                "name": project["name"],
                "description": project["description"],
                "intended_users": project["intended_users"],
                "tech_stack": project.get("tech_stack", []),
                "detected_category": project.get("detected_category"),
            },
            "run": run,
            "engine_results": results,
            "requirements": requirements,
            "evidence_records": evidence,
            "recommendations": recommendations,
        }
        content = json.dumps(payload, indent=2)
    elif report_format == "markdown":
        md = [
            f"# {title}",
            "",
            "- **Platform:** VERIFLOW (*Don't Just Build Software. Prove It Works.*)",
            f"- **Challenge Vertical:** `{challenge_vertical}`",
            f"- **Project:** {project['name']} (`{project['id']}`)",
            f"- **Run:** {run['run_label']} (`{run['id']}`)",
            f"- **Generated:** {now}",
            "",
            "## Summary",
            f"- Passed Checks: **{run['passed_checks']}**",
            f"- Failed Checks: **{run['failed_checks']}**",
            f"- Skipped Checks: **{run['skipped_checks']}**",
            f"- Error Checks: **{run['error_checks']}**",
            f"- Requirement Coverage: **{run['requirement_coverage_pct']}%**",
            "",
            "## Engine Results",
        ]
        for res in results:
            md.append(f"- **{res['category']}** — `{res['status']}`: {res['summary']} ({round(res['duration_ms'], 1)} ms)")
        md.extend(["", "## Evidence Records (Proof Engine)"])
        for ev in evidence:
            md.append(
                f"- `{ev['verification_id']}` | **{ev['status']}** | [{ev['category']}] {ev['check_name']} — "
                f"Expected: {ev['expected_result']} | Actual: {ev['actual_result']} | Ref: `{ev['evidence_reference']}`"
            )
        md.extend(["", "## Prioritized Recommendations"])
        if not recommendations:
            md.append("- No open failure recommendations.")
        for rec in recommendations:
            md.append(
                f"{rec['priority_rank']}. **[{rec['severity'].upper()}] {rec['title']}** — {rec['what_is_wrong']} "
                f"Suggested fix: {rec['suggested_correction']}"
            )
        content = "\n".join(md)
    else:
        rows = "".join(
            f"<tr><td>{html.escape(ev['verification_id'])}</td><td>{html.escape(ev['category'])}</td>"
            f"<td>{html.escape(ev['check_name'])}</td><td><strong>{html.escape(ev['status'])}</strong></td>"
            f"<td>{html.escape(ev['actual_result'])}</td><td>{html.escape(ev['evidence_reference'])}</td></tr>"
            for ev in evidence
        )
        content = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>{html.escape(title)}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1040px;margin:2rem auto;color:#0f172a}}table{{width:100%;border-collapse:collapse;margin-top:1rem}}th,td{{border:1px solid #cbd5e1;padding:8px;text-align:left;font-size:14px}}th{{background:#f1f5f9}}</style>
</head>
<body>
<h1>{html.escape(title)}</h1>
<p><strong>Project:</strong> {html.escape(project['name'])} | <strong>Run:</strong> {html.escape(run['run_label'])} | <strong>Vertical:</strong> {html.escape(challenge_vertical)}</p>
<p><strong>Passed:</strong> {run['passed_checks']} | <strong>Failed:</strong> {run['failed_checks']} | <strong>Skipped:</strong> {run['skipped_checks']} | <strong>Requirement Coverage:</strong> {run['requirement_coverage_pct']}%</p>
<h2>Proof Engine Evidence Records</h2>
<table><thead><tr><th>Verification ID</th><th>Engine</th><th>Check</th><th>Status</th><th>Actual Result</th><th>Reference</th></tr></thead>
<tbody>{rows}</tbody></table>
</body></html>"""

    return {
        "id": f"rep_{uuid.uuid4().hex[:14]}",
        "project_id": project["id"],
        "run_id": run["id"],
        "user_id": project["user_id"],
        "title": title,
        "format": report_format,
        "content": content,
        "summary": summary,
        "created_at": now,
    }
