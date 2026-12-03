"""Engine 6: Problem Statement Alignment — maps requirements strictly to executed evidence."""
import re
from typing import Any, Dict, List

from app.engines.base import CheckEvidence, EngineRunOutput, Timer, aggregate_status
from app.models.domain import EngineCategory, SeverityLevel, VerificationStatus

KEYWORD_ENGINE_HINTS = {
    EngineCategory.SECURITY.value: {"auth", "login", "password", "secret", "sql", "inject", "token", "encrypt", "hash", "xss", "privacy", "role", "permission", "authorization", "payment", "credential"},
    EngineCategory.ACCESSIBILITY.value: {"wcag", "accessibility", "aria", "label", "contrast", "keyboard", "screen reader", "alt", "semantic", "a11y"},
    EngineCategory.EFFICIENCY.value: {"performance", "latency", "speed", "fast", "scale", "efficient", "memory", "complexity", "bundle", "throughput"},
    EngineCategory.TESTING.value: {"grade", "score", "calculate", "compute", "accuracy", "correct", "test", "unit", "integration", "validation", "submit", "workflow", "checkout"},
    EngineCategory.CODE_QUALITY.value: {"maintainable", "modular", "clean", "duplicate", "lint", "syntax", "quality", "refactor"},
}


def extract_candidate_requirements(description: str) -> List[str]:
    """Extract candidate clauses from project description when formal requirements are sparse."""
    clauses = re.split(r"[.\n;]+", description)
    return [c.strip() for c in clauses if len(c.strip()) >= 12][:6]


def _infer_relevant_engines(req: Dict[str, Any]) -> List[str]:
    explicit = req.get("linked_engines") or []
    if explicit:
        return list(explicit)
    text = f"{req.get('title', '')} {req.get('description', '')} {req.get('expected_behavior', '')}".lower()
    matched = []
    for engine, keywords in KEYWORD_ENGINE_HINTS.items():
        if any(kw in text for kw in keywords):
            matched.append(engine)
    return matched or [EngineCategory.TESTING.value]


def run_alignment_engine(
    project: Dict[str, Any],
    requirements: List[Dict[str, Any]],
    prior_evidence: List[Dict[str, Any]],
) -> EngineRunOutput:
    timer = Timer()
    category = EngineCategory.ALIGNMENT.value
    checks: List[CheckEvidence] = []

    if not requirements:
        candidates = extract_candidate_requirements(project.get("description", ""))
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Requirement Specification Presence",
                expected_result="Explicit functional and non-functional requirements defined for traceability",
                actual_result=(
                    f"No formal requirements defined yet. Extracted {len(candidates)} candidate clause(s) from project description "
                    "(unproven until converted to tracked requirements and verified)."
                ),
                status=VerificationStatus.FAIL,
                severity=SeverityLevel.MEDIUM,
                reproduction_guidance="Open Project Workspace -> Requirements and define testable requirements.",
                recommended_remediation="Add explicit functional and non-functional requirements so VERIFLOW can map evidence.",
                measurement={"candidate_clauses": candidates, "coverage_percent": 0.0},
                duration_ms=timer.elapsed_ms(),
            )
        )
        return EngineRunOutput(
            category=category,
            status=VerificationStatus.FAIL,
            summary="0 formal requirements defined; alignment cannot be proven.",
            duration_ms=timer.elapsed_ms(),
            checks=checks,
            metrics={"total_requirements": 0, "verified_count": 0, "failing_count": 0, "untested_count": 0, "coverage_percent": 0.0, "requirement_mappings": []},
        )

    evidence_by_category: Dict[str, List[Dict[str, Any]]] = {}
    for ev in prior_evidence:
        evidence_by_category.setdefault(ev["category"], []).append(ev)

    verified_count = 0
    failing_count = 0
    untested_count = 0
    mappings: List[Dict[str, Any]] = []

    for req in requirements:
        req_id = req["id"]
        req_title = req["title"]
        linked = _infer_relevant_engines(req)

        matched_ev: List[Dict[str, Any]] = []
        for cat in linked:
            matched_ev.extend(evidence_by_category.get(cat, []))

        executed = [e for e in matched_ev if e["status"] in {VerificationStatus.PASS.value, VerificationStatus.FAIL.value, VerificationStatus.ERROR.value}]
        failed = [e for e in executed if e["status"] in {VerificationStatus.FAIL.value, VerificationStatus.ERROR.value}]

        if not executed:
            untested_count += 1
            req_status = "untested"
            check_status = VerificationStatus.FAIL
            severity = SeverityLevel.MEDIUM if req.get("priority") in {"medium", "low"} else SeverityLevel.HIGH
            actual = f"No executed evidence found across linked engines ({', '.join(linked)}); alignment is unproven."
            remediation = f"Upload relevant code/tests and run {', '.join(linked)} engines to gather real evidence."
        elif failed:
            failing_count += 1
            req_status = "failing"
            check_status = VerificationStatus.FAIL
            severity = SeverityLevel.HIGH if req.get("priority") in {"critical", "high"} else SeverityLevel.MEDIUM
            top_fail = failed[0]
            actual = f"{len(failed)}/{len(executed)} mapped check(s) failed (e.g., {top_fail['check_name']}: {top_fail['actual_result']})"
            remediation = top_fail.get("recommended_remediation") or "Fix failing checks and rerun verification."
        else:
            verified_count += 1
            req_status = "verified"
            check_status = VerificationStatus.PASS
            severity = SeverityLevel.INFO
            actual = f"All {len(executed)} mapped executed check(s) passed across {', '.join(sorted({e['category'] for e in executed}))}"
            remediation = "Requirement is backed by current verification evidence."

        ev_ids = [e["id"] for e in executed[:15]]
        mappings.append(
            {
                "requirement_id": req_id,
                "title": req_title,
                "req_type": req.get("req_type", "functional"),
                "priority": req.get("priority", "high"),
                "linked_engines": linked,
                "status": req_status,
                "evidence_ids": ev_ids,
                "executed_count": len(executed),
                "failed_count": len(failed),
            }
        )

        checks.append(
            CheckEvidence(
                category=category,
                check_name=f"Requirement Traceability: {req_title}",
                expected_result=req.get("expected_behavior", req_title),
                actual_result=actual,
                status=check_status,
                severity=severity,
                evidence_reference=f"req:{req_id}",
                reproduction_guidance=f"Inspect linked engine runs ({', '.join(linked)}) for requirement '{req_title}'.",
                recommended_remediation=remediation,
                measurement={"requirement_id": req_id, "mapped_evidence_count": len(executed), "failed_count": len(failed)},
                duration_ms=1.0,
            )
        )

    total = len(requirements)
    coverage_pct = round((verified_count / total) * 100.0, 1) if total else 0.0
    overall = aggregate_status(checks)
    summary = (
        f"Requirement alignment: {verified_count}/{total} verified ({coverage_pct}%), "
        f"{failing_count} failing, {untested_count} untested."
    )
    return EngineRunOutput(
        category=category,
        status=overall,
        summary=summary,
        duration_ms=timer.elapsed_ms(),
        checks=checks,
        metrics={
            "total_requirements": total,
            "verified_count": verified_count,
            "failing_count": failing_count,
            "untested_count": untested_count,
            "coverage_percent": coverage_pct,
            "requirement_mappings": mappings,
        },
    )
