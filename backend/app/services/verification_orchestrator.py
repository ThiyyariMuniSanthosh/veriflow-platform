"""Verification Orchestrator — executes engines safely and records Proof Engine artifacts."""
import uuid
from typing import Any, Dict, List, Optional

from app.engines.accessibility import run_accessibility_engine
from app.engines.alignment import run_alignment_engine
from app.engines.base import EngineRunOutput
from app.engines.code_quality import run_code_quality_engine
from app.engines.efficiency import run_efficiency_engine
from app.engines.security import run_security_engine
from app.engines.testing import run_testing_engine
from app.models.domain import ALL_ENGINES, EngineCategory, RunState, VerificationStatus
from app.services.firebase_service import DataStore, utc_now_iso
from app.services.proof_service import annotate_previous_evidence
from app.services.recommendation_service import build_recommendations
from app.services.storage_service import get_project_workspace_dir


def execute_verification_run(
    store: DataStore,
    project: Dict[str, Any],
    run_id: str,
    selected_engines: List[str],
    target_url: Optional[str] = None,
    authorized_target_confirmed: bool = False,
) -> None:
    """Execute requested verification engines and store results, evidence, and recommendations."""
    project_id = project["id"]
    user_id = project["user_id"]

    run_doc = store.get_doc("verification_runs", run_id, user_id)
    if not run_doc:
        return

    run_doc["state"] = RunState.RUNNING.value
    store.put_doc("verification_runs", run_id, user_id, run_doc, project_id=project_id)

    try:
        workspace = get_project_workspace_dir(project_id, store.settings)
        requirements = store.list_docs("project_requirements", user_id, project_id=project_id)

        previous_run_id = run_doc.get("previous_run_id")
        previous_evidence: List[Dict[str, Any]] = []
        previous_eff_metrics: Optional[Dict[str, Any]] = None
        if previous_run_id:
            previous_evidence = store.list_docs(
                "evidence_records", user_id, project_id=project_id, run_id=previous_run_id
            )
            prev_results = store.list_docs(
                "verification_results", user_id, project_id=project_id, run_id=previous_run_id
            )
            for res in prev_results:
                if res.get("category") == EngineCategory.EFFICIENCY.value:
                    previous_eff_metrics = res.get("metrics")

        engines_to_run = [e for e in ALL_ENGINES if e in selected_engines]
        if not engines_to_run:
            engines_to_run = list(ALL_ENGINES)

        non_alignment = [e for e in engines_to_run if e != EngineCategory.ALIGNMENT.value]
        all_outputs: List[EngineRunOutput] = []
        all_evidence: List[Dict[str, Any]] = []

        for engine in non_alignment:
            if engine == EngineCategory.CODE_QUALITY.value:
                out = run_code_quality_engine(workspace)
            elif engine == EngineCategory.SECURITY.value:
                out = run_security_engine(workspace)
            elif engine == EngineCategory.EFFICIENCY.value:
                out = run_efficiency_engine(workspace, previous_metrics=previous_eff_metrics)
            elif engine == EngineCategory.TESTING.value:
                out = run_testing_engine(workspace)
            elif engine == EngineCategory.ACCESSIBILITY.value:
                out = run_accessibility_engine(
                    workspace,
                    target_url=target_url or project.get("target_url"),
                    authorized_target_confirmed=authorized_target_confirmed
                    or bool(project.get("authorized_target_confirmed")),
                )
            else:
                continue

            all_outputs.append(out)
            for chk in out.checks:
                all_evidence.append(chk.to_record(run_id=run_id, project_id=project_id, user_id=user_id))

        if EngineCategory.ALIGNMENT.value in engines_to_run:
            align_out = run_alignment_engine(project, requirements, all_evidence)
            all_outputs.append(align_out)
            for chk in align_out.checks:
                all_evidence.append(chk.to_record(run_id=run_id, project_id=project_id, user_id=user_id))

            # Update requirement verification statuses with actual linked evidence IDs
            mappings = align_out.metrics.get("requirement_mappings", [])
            req_map = {r["id"]: r for r in requirements}
            for mp in mappings:
                req = req_map.get(mp["requirement_id"])
                if req:
                    req["verification_status"] = mp["status"]
                    req["evidence_ids"] = mp["evidence_ids"]
                    req["updated_at"] = utc_now_iso()
                    store.put_doc("project_requirements", req["id"], user_id, req, project_id=project_id)

        if previous_run_id and previous_evidence:
            all_evidence = annotate_previous_evidence(all_evidence, previous_evidence, previous_run_id)

        now = utc_now_iso()
        total_duration = 0.0
        for out in all_outputs:
            total_duration += out.duration_ms
            passed_n = sum(1 for c in out.checks if c.status == VerificationStatus.PASS)
            failed_n = sum(1 for c in out.checks if c.status == VerificationStatus.FAIL)
            skipped_n = sum(1 for c in out.checks if c.status == VerificationStatus.SKIPPED)
            error_n = sum(1 for c in out.checks if c.status == VerificationStatus.ERROR)

            res_doc = {
                "id": f"res_{uuid.uuid4().hex[:14]}",
                "run_id": run_id,
                "project_id": project_id,
                "user_id": user_id,
                "category": out.category,
                "status": out.status.value,
                "summary": out.summary,
                "duration_ms": round(out.duration_ms, 2),
                "passed_count": passed_n,
                "failed_count": failed_n,
                "skipped_count": skipped_n,
                "error_count": error_n,
                "metrics": out.metrics,
                "created_at": now,
            }
            store.put_doc("verification_results", res_doc["id"], user_id, res_doc, project_id=project_id)

        for ev in all_evidence:
            store.put_doc("evidence_records", ev["id"], user_id, ev, project_id=project_id)

        recommendations = build_recommendations(project, run_id, requirements, all_evidence)
        for rec in recommendations:
            store.put_doc("recommendations", rec["id"], user_id, rec, project_id=project_id)

        # Summary counters across executed non-alignment + alignment evidence
        passed_total = sum(1 for e in all_evidence if e["status"] == VerificationStatus.PASS.value)
        failed_total = sum(1 for e in all_evidence if e["status"] == VerificationStatus.FAIL.value)
        skipped_total = sum(1 for e in all_evidence if e["status"] == VerificationStatus.SKIPPED.value)
        error_total = sum(1 for e in all_evidence if e["status"] == VerificationStatus.ERROR.value)

        cov_pct = 0.0
        for out in all_outputs:
            if out.category == EngineCategory.ALIGNMENT.value:
                cov_pct = float(out.metrics.get("coverage_percent", 0.0))

        run_doc.update(
            {
                "state": RunState.COMPLETED.value,
                "completed_at": now,
                "total_duration_ms": round(total_duration, 2),
                "passed_checks": passed_total,
                "failed_checks": failed_total,
                "skipped_checks": skipped_total,
                "error_checks": error_total,
                "requirement_coverage_pct": cov_pct,
            }
        )
        store.put_doc("verification_runs", run_id, user_id, run_doc, project_id=project_id)

        project["latest_run_id"] = run_id
        project["updated_at"] = now
        store.put_doc("projects", project_id, user_id, project)
    except Exception as exc:
        run_doc.update(
            {
                "state": RunState.FAILED.value,
                "completed_at": utc_now_iso(),
                "error_message": str(exc)[:300],
            }
        )
        store.put_doc("verification_runs", run_id, user_id, run_doc, project_id=project_id)
