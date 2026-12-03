"""Explainable Recommendation & Decision Engine for VERIFLOW."""
import uuid
from typing import Any, Dict, List

from app.models.domain import SeverityLevel, VerificationStatus
from app.services.firebase_service import utc_now_iso

SEVERITY_WEIGHT = {
    SeverityLevel.CRITICAL.value: 4,
    SeverityLevel.HIGH.value: 3,
    SeverityLevel.MEDIUM.value: 2,
    SeverityLevel.LOW.value: 1,
    SeverityLevel.INFO.value: 0,
}

REQ_PRIORITY_WEIGHT = {
    "critical": 3,
    "high": 2,
    "medium": 1,
    "low": 0,
}


def _estimate_likelihood(ev: Dict[str, Any]) -> str:
    name = ev.get("check_name", "").lower()
    cat = ev.get("category", "")
    if any(k in name for k in ("secret", "sql injection", "eval", "pytest:", "label", "contrast")):
        return "high"
    if cat in {"security", "testing", "accessibility"}:
        return "medium"
    return "medium" if ev.get("severity") in {"high", "critical"} else "low"


def _estimate_impact(ev: Dict[str, Any], project_category: str) -> str:
    sev = ev.get("severity", "medium")
    cat = ev.get("category", "")
    if sev == "critical":
        return f"severe ({project_category} data/integrity exposure)"
    if cat == "testing" and sev == "high":
        return f"high (broken core behavior in {project_category})"
    if cat == "accessibility" and sev in {"high", "medium"}:
        return "high (blocks keyboard/screen-reader users & WCAG compliance)"
    if sev == "high":
        return f"high ({project_category} reliability or security risk)"
    return "moderate (maintainability or operational degradation)"


def build_recommendations(
    project: Dict[str, Any],
    run_id: str,
    requirements: List[Dict[str, Any]],
    evidence_records: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Generate transparent, prioritized recommendations backed strictly by failed/error evidence."""
    project_id = project["id"]
    user_id = project["user_id"]
    project_cat = project.get("detected_category", "web_application")

    actionable = [
        ev for ev in evidence_records
        if ev["status"] in {VerificationStatus.FAIL.value, VerificationStatus.ERROR.value}
        and ev["category"] != "alignment"
    ]

    # Map categories to matching requirement titles & highest requirement priority
    cat_reqs: Dict[str, List[Dict[str, Any]]] = {}
    for req in requirements:
        linked = req.get("linked_engines") or []
        text = f"{req.get('title', '')} {req.get('description', '')}".lower()
        for ev in actionable:
            cat = ev["category"]
            if cat in linked or cat.replace("_", " ") in text or (cat == "testing" and "accuracy" in text):
                cat_reqs.setdefault(cat, []).append(req)

    ranked_items = []
    for ev in actionable:
        sev = ev.get("severity", "medium")
        likelihood = _estimate_likelihood(ev)
        impact = _estimate_impact(ev, project_cat)
        matched_reqs = cat_reqs.get(ev["category"], [])
        top_req = (
            max(matched_reqs, key=lambda r: REQ_PRIORITY_WEIGHT.get(r.get("priority", "medium"), 1))
            if matched_reqs
            else None
        )
        req_weight = REQ_PRIORITY_WEIGHT.get(top_req.get("priority", "medium"), 1) if top_req else 0
        likelihood_weight = {"high": 3, "medium": 2, "low": 1}[likelihood]
        sev_weight = SEVERITY_WEIGHT.get(sev, 1)

        # Transparent deterministic ordering tuple (never exposed as an unexplained magic score)
        sort_tuple = (sev_weight, likelihood_weight, req_weight)
        rationale = (
            f"Ranked by: severity={sev.upper()}, likelihood={likelihood.upper()}, "
            f"impact='{impact}', project_context='{project_cat}'"
            + (f", linked_requirement='{top_req['title']}' ({top_req['priority']})" if top_req else ", no formal requirement linked yet")
            + "."
        )
        ranked_items.append((sort_tuple, ev, likelihood, impact, top_req, rationale))

    ranked_items.sort(key=lambda item: item[0], reverse=True)

    recommendations: List[Dict[str, Any]] = []
    now = utc_now_iso()
    for idx, (_, ev, likelihood, impact, top_req, rationale) in enumerate(ranked_items, start=1):
        recommendations.append(
            {
                "id": f"rec_{uuid.uuid4().hex[:14]}",
                "project_id": project_id,
                "run_id": run_id,
                "user_id": user_id,
                "title": ev["check_name"],
                "category": ev["category"],
                "severity": ev["severity"],
                "likelihood": likelihood,
                "impact": impact,
                "priority_rank": idx,
                "priority_rationale": rationale,
                "what_is_wrong": ev["actual_result"],
                "why_it_matters": (
                    f"In a {project_cat.replace('_', ' ')} application targeting '{project.get('intended_users', 'users')}', "
                    f"this issue carries {impact}."
                ),
                "related_requirement": top_req["title"] if top_req else f"General {ev['category'].replace('_', ' ')} baseline",
                "supporting_evidence_ids": [ev["id"]],
                "suggested_correction": ev["recommended_remediation"],
                "how_to_verify": f"{ev['reproduction_guidance']} Then rerun VERIFLOW '{ev['category']}' verification and confirm status=PASS.",
                "status": "open",
                "created_at": now,
            }
        )

    return recommendations
