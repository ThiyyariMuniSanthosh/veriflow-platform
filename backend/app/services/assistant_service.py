"""Context-Aware VERIFLOW Assistant — domain classification, risk planning, and evidence-grounded Q&A."""
import uuid
from typing import Any, Dict, List, Optional

from app.config import get_settings
from app.engines.alignment import extract_candidate_requirements
from app.models.domain import EngineCategory
from app.services.firebase_service import utc_now_iso
from app.services.storage_service import redact_text_secrets

DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "student_examination": {
        "keywords": {"exam", "student", "quiz", "grade", "grading", "classroom", "university", "school", "test portal", "assessment"},
        "label": "Student Examination & Assessment Platform",
        "risks": [
            "Unauthorized exam submission or grade tampering (authentication & authorization)",
            "Student PII / academic record exposure via SQL injection or hardcoded secrets",
            "Result calculation accuracy bugs (e.g., grade boundary errors)",
            "Input validation bypasses on scores and student identifiers",
            "WCAG accessibility barriers preventing assistive-technology students from completing exams",
        ],
        "recommended_engines": [
            (EngineCategory.SECURITY.value, "Critical to protect student PII, prevent SQL injection, and eliminate hardcoded signing secrets."),
            (EngineCategory.TESTING.value, "Verifies grading formulas, boundary conditions, and submission validation against real test cases."),
            (EngineCategory.ACCESSIBILITY.value, "Ensures every student—including keyboard and screen-reader users—can navigate and submit exams."),
            (EngineCategory.ALIGNMENT.value, "Proves each functional and academic integrity requirement is backed by real test evidence."),
            (EngineCategory.CODE_QUALITY.value, "Keeps grading and validation logic maintainable and free of duplicated rules."),
            (EngineCategory.EFFICIENCY.value, "Prevents O(N^2) bottlenecks when processing bulk student submissions."),
        ],
    },
    "ecommerce_shopping": {
        "keywords": {"shop", "store", "cart", "checkout", "payment", "ecommerce", "e-commerce", "order", "catalog", "stripe", "merchant"},
        "label": "E-Commerce & Online Shopping Platform",
        "risks": [
            "Payment workflow manipulation and unauthorized order status updates",
            "Exposed payment/API keys or vulnerable dependencies",
            "Cart total and discount calculation integrity bugs",
            "Slow catalog search / N+1 query latency causing checkout abandonment",
            "Inaccessible checkout forms reducing conversion and violating ADA/WCAG standards",
        ],
        "recommended_engines": [
            (EngineCategory.SECURITY.value, "Detects exposed payment keys, injection vectors, and vulnerable packages."),
            (EngineCategory.TESTING.value, "Validates cart math, checkout state transitions, and edge-case totals."),
            (EngineCategory.EFFICIENCY.value, "Identifies quadratic loops and blocking I/O in catalog/checkout paths."),
            (EngineCategory.ACCESSIBILITY.value, "Audits checkout form labels, contrast, and keyboard navigation."),
            (EngineCategory.ALIGNMENT.value, "Maps payment, authorization, and order integrity requirements to proof."),
            (EngineCategory.CODE_QUALITY.value, "Flags complex branching in pricing/tax logic."),
        ],
    },
    "healthcare_clinical": {
        "keywords": {"patient", "clinic", "hospital", "medical", "health", "ehr", "fhir", "diagnosis", "telemedicine", "doctor"},
        "label": "Healthcare & Clinical Application",
        "risks": [
            "Protected Health Information (PHI) exposure or weak cryptographic hashing",
            "Missing authorization checks across patient records",
            "Clinical dosage/triage calculation defects",
            "Accessibility failures for patients with visual or motor impairments",
        ],
        "recommended_engines": [
            (EngineCategory.SECURITY.value, "Guards PHI handling, encryption strength, and credential hygiene."),
            (EngineCategory.TESTING.value, "Verifies triage/dosage logic and validation rules."),
            (EngineCategory.ACCESSIBILITY.value, "Checks WCAG compliance for diverse patient accessibility needs."),
            (EngineCategory.ALIGNMENT.value, "Traces safety and privacy requirements to verified evidence."),
            (EngineCategory.CODE_QUALITY.value, "Ensures clinical rules remain readable and auditable."),
            (EngineCategory.EFFICIENCY.value, "Prevents latency spikes during concurrent clinical lookups."),
        ],
    },
    "general_software": {
        "keywords": set(),
        "label": "General Web / Software Application",
        "risks": [
            "Hardcoded credentials, vulnerable dependencies, or unsafe input handling",
            "Unverified core business logic lacking automated test assertions",
            "Maintainability debt and duplicated logic increasing regression risk",
            "Unproven requirements with no linked verification evidence",
        ],
        "recommended_engines": [
            (EngineCategory.SECURITY.value, "Scans for secrets, SAST issues, and vulnerable dependencies."),
            (EngineCategory.CODE_QUALITY.value, "Evaluates syntax, complexity, duplication, and maintainability."),
            (EngineCategory.TESTING.value, "Discovers and runs automated tests in an isolated environment."),
            (EngineCategory.EFFICIENCY.value, "Measures footprint and flags algorithmic/async bottlenecks."),
            (EngineCategory.ACCESSIBILITY.value, "Checks semantic HTML, labels, contrast, and keyboard support."),
            (EngineCategory.ALIGNMENT.value, "Verifies which stated requirements actually have proof."),
        ],
    },
}


def classify_project_domain(description: str, intended_users: str, tech_stack: List[str]) -> str:
    combined = f"{description} {intended_users} {' '.join(tech_stack)}".lower()
    best_key = "general_software"
    best_hits = 0
    for key, profile in DOMAIN_PROFILES.items():
        if key == "general_software":
            continue
        hits = sum(1 for kw in profile["keywords"] if kw in combined)
        if hits > best_hits:
            best_hits = hits
            best_key = key
    return best_key


def build_context_analysis(
    project: Dict[str, Any],
    requirements: List[Dict[str, Any]],
    latest_run: Optional[Dict[str, Any]],
    previous_run: Optional[Dict[str, Any]],
    evidence: List[Dict[str, Any]],
    recommendations: List[Dict[str, Any]],
) -> Dict[str, Any]:
    domain_key = classify_project_domain(
        project.get("description", ""),
        project.get("intended_users", ""),
        project.get("tech_stack", []),
    )
    profile = DOMAIN_PROFILES[domain_key]

    missing_requirements = []
    if not requirements:
        candidates = extract_candidate_requirements(project.get("description", ""))
        missing_requirements = [
            f"Convert description clause into tracked requirement: '{c}'" for c in candidates[:3]
        ] or ["Add at least 3 functional and non-functional requirements (auth, core accuracy, accessibility)."]
    else:
        untested_reqs = [r["title"] for r in requirements if r.get("verification_status") == "untested"]
        if untested_reqs:
            missing_requirements = [f"Untested requirement lacking executed proof: '{t}'" for t in untested_reqs]

    untested_areas = []
    if project.get("source_files_count", 0) == 0:
        untested_areas.append("No source files uploaded yet — static, security, efficiency, and test engines cannot verify implementation.")
    elif latest_run:
        skipped = [e["check_name"] for e in evidence if e["status"] == "SKIPPED"]
        if skipped:
            untested_areas.extend([f"Skipped check (not verified): {name}" for name in skipped[:5]])
    else:
        untested_areas.append("No verification run executed yet — zero requirements are proven.")

    run_comparison_summary = None
    if latest_run and previous_run:
        pass_delta = latest_run["passed_checks"] - previous_run["passed_checks"]
        fail_delta = latest_run["failed_checks"] - previous_run["failed_checks"]
        cov_delta = round(latest_run["requirement_coverage_pct"] - previous_run["requirement_coverage_pct"], 1)
        run_comparison_summary = (
            f"Comparing '{latest_run['run_label']}' vs '{previous_run['run_label']}': "
            f"passed checks {pass_delta:+d}, failed checks {fail_delta:+d}, "
            f"requirement coverage {cov_delta:+.1f}%."
        )

    return {
        "project_id": project["id"],
        "domain_key": domain_key,
        "domain_label": profile["label"],
        "intended_users": project.get("intended_users", ""),
        "tech_stack": project.get("tech_stack", []),
        "identified_risks": profile["risks"],
        "recommended_plan": [
            {"engine": eng, "why_relevant": reason} for eng, reason in profile["recommended_engines"]
        ],
        "missing_requirements_and_gaps": missing_requirements,
        "untested_areas": untested_areas,
        "top_priorities": [
            {
                "rank": r["priority_rank"],
                "title": r["title"],
                "severity": r["severity"],
                "why_it_matters": r["why_it_matters"],
                "evidence_id": r["supporting_evidence_ids"][0] if r["supporting_evidence_ids"] else None,
            }
            for r in recommendations[:5]
        ],
        "run_comparison_summary": run_comparison_summary,
        "verification_truth_note": (
            "VERIFLOW strictly separates executed proof from recommendations: "
            "no check is reported as PASS unless it was actually executed and passed."
        ),
    }


def generate_assistant_reply(
    user_message: str,
    project: Dict[str, Any],
    requirements: List[Dict[str, Any]],
    latest_run: Optional[Dict[str, Any]],
    previous_run: Optional[Dict[str, Any]],
    evidence: List[Dict[str, Any]],
    recommendations: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Generate a context-aware reply using optional Gemini API or clearly labelled local rules engine."""
    settings = get_settings()
    analysis = build_context_analysis(
        project=project,
        requirements=requirements,
        latest_run=latest_run,
        previous_run=previous_run,
        evidence=evidence,
        recommendations=recommendations,
    )

    if settings.gemini_configured:
        try:
            from google import genai

            client = genai.Client(api_key=settings.gemini_api_key)
            safe_prompt = redact_text_secrets(
                f"""You are the VERIFLOW Intelligent Verification Assistant.
Project: {project['name']} ({analysis['domain_label']})
Intended Users: {project['intended_users']}
Tech Stack: {', '.join(project.get('tech_stack', []))}
Requirements ({len(requirements)}): {[r['title'] + ' [' + r['verification_status'] + ']' for r in requirements]}
Latest Run: {latest_run['state'] if latest_run else 'None'} | Passed: {latest_run['passed_checks'] if latest_run else 0} | Failed: {latest_run['failed_checks'] if latest_run else 0} | Coverage: {latest_run['requirement_coverage_pct'] if latest_run else 0}%
Top Findings: {analysis['top_priorities']}
Comparison: {analysis['run_comparison_summary']}
Untested/Skipped: {analysis['untested_areas']}

RULES:
- Never claim a test passed unless it is in the executed PASS evidence above.
- Explain why checks matter for this specific project and target users.
- Provide actionable remediation steps.

User Question: {user_message}"""
            )
            response = client.models.generate_content(model=settings.gemini_model, contents=safe_prompt)
            if response and response.text:
                return {
                    "id": f"msg_{uuid.uuid4().hex[:14]}",
                    "project_id": project["id"],
                    "user_id": project["user_id"],
                    "role": "assistant",
                    "content": response.text.strip(),
                    "mode": f"gemini_ai_assisted ({settings.gemini_model})",
                    "analysis_snapshot": analysis,
                    "created_at": utc_now_iso(),
                }
        except Exception:
            # Fall back transparently to deterministic rules engine on API/network issue
            pass

    # Deterministic, transparent, context-aware local rules engine
    q = user_message.lower()
    lines: List[str] = [
        "**Context Mode:** Local Context-Aware Rules Engine (`GEMINI_API_KEY` not configured — zero fabricated AI claims)",
        f"**Project Classification:** {analysis['domain_label']} for `{analysis['intended_users']}`",
    ]

    if "compare" in q or "previous" in q or "before" in q or "diff" in q:
        if analysis["run_comparison_summary"]:
            lines.append(f"**Run Comparison:** {analysis['run_comparison_summary']}")
        else:
            lines.append("**Run Comparison:** Fewer than two completed verification runs exist for this project yet. Run verification again after applying fixes to compare deltas.")
    elif "plan" in q or "which check" in q or "select" in q or "risk" in q:
        lines.append("**Key Domain Risks:**")
        for r in analysis["identified_risks"]:
            lines.append(f"- {r}")
        lines.append("**Recommended Verification Engines & Rationale:**")
        for item in analysis["recommended_plan"]:
            lines.append(f"- `{item['engine']}`: {item['why_relevant']}")
    elif "missing" in q or "untested" in q or "requirement" in q or "coverage" in q:
        lines.append("**Missing Requirements & Unverified Areas:**")
        for gap in analysis["missing_requirements_and_gaps"]:
            lines.append(f"- {gap}")
        for area in analysis["untested_areas"]:
            lines.append(f"- {area}")
    else:
        if not latest_run:
            lines.append("**Current Verification Status:** No verification run has executed yet, so **0 checks are proven**.")
            lines.append("**Recommended Starting Plan:**")
            for item in analysis["recommended_plan"][:4]:
                lines.append(f"- Run `{item['engine']}` — {item['why_relevant']}")
        else:
            lines.append(
                f"**Latest Executed Run (`{latest_run['run_label']}`):** "
                f"{latest_run['passed_checks']} passed, {latest_run['failed_checks']} failed, "
                f"{latest_run['skipped_checks']} skipped, requirement coverage {latest_run['requirement_coverage_pct']}%."
            )
            if recommendations:
                lines.append("**Highest-Priority Actionable Fixes (Evidence-Backed):**")
                for rec in recommendations[:3]:
                    lines.append(
                        f"{rec['priority_rank']}. **[{rec['severity'].upper()}] {rec['title']}** — {rec['what_is_wrong']} "
                        f"Fix: {rec['suggested_correction']} (Evidence: `{rec['supporting_evidence_ids'][0]}`)"
                    )
            else:
                lines.append("**Findings:** All executed checks in the selected scope passed. Review any skipped checks or untested requirements before release.")

        if analysis["missing_requirements_and_gaps"]:
            lines.append("**Gaps to Address:** " + "; ".join(analysis["missing_requirements_and_gaps"][:2]))

    return {
        "id": f"msg_{uuid.uuid4().hex[:14]}",
        "project_id": project["id"],
        "user_id": project["user_id"],
        "role": "assistant",
        "content": "\n\n".join(lines),
        "mode": "local_context_rules_engine",
        "analysis_snapshot": analysis,
        "created_at": utc_now_iso(),
    }
