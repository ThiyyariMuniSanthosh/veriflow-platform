"""Verification execution, Proof Engine evidence, recommendations, and run comparison APIs."""
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from app.models.domain import ALL_ENGINES, RunState
from app.routes.deps import get_current_user, get_owned_project
from app.schemas.api import (
    EvidenceRecord,
    RecommendationRecord,
    RunComparisonResponse,
    StartVerificationRequest,
    VerificationResultRecord,
    VerificationRunRecord,
)
from app.services.firebase_service import DataStore, get_store, utc_now_iso
from app.services.proof_service import compare_runs
from app.services.verification_orchestrator import execute_verification_run

router = APIRouter(prefix="/api", tags=["Verification & Proof Engine"])


@router.post("/projects/{project_id}/verify", response_model=VerificationRunRecord, status_code=202)
def start_verification(
    payload: StartVerificationRequest,
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False, description="Execute synchronously when true"),
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    """Start a real verification run across selected engines."""
    selected = [e.value for e in payload.engines] if payload.engines else (project.get("selected_engines") or list(ALL_ENGINES))
    existing_runs = store.list_docs("verification_runs", project["user_id"], project_id=project["id"])
    completed_runs = [r for r in existing_runs if r.get("state") == RunState.COMPLETED.value]
    previous_run_id = completed_runs[0]["id"] if completed_runs else None

    run_number = len(existing_runs) + 1
    run_id = f"run_{uuid.uuid4().hex[:12]}"
    run_label = payload.run_label.strip() if payload.run_label else f"Run #{run_number} ({project.get('source_label', 'workspace')})"

    run_doc = {
        "id": run_id,
        "project_id": project["id"],
        "user_id": project["user_id"],
        "run_label": run_label,
        "state": RunState.QUEUED.value,
        "selected_engines": selected,
        "source_label": project.get("source_label", "none"),
        "started_at": utc_now_iso(),
        "completed_at": None,
        "total_duration_ms": 0.0,
        "passed_checks": 0,
        "failed_checks": 0,
        "skipped_checks": 0,
        "error_checks": 0,
        "requirement_coverage_pct": 0.0,
        "previous_run_id": previous_run_id,
        "error_message": None,
    }
    store.put_doc("verification_runs", run_id, project["user_id"], run_doc, project_id=project["id"])

    if sync:
        execute_verification_run(
            store,
            project,
            run_id,
            selected,
            target_url=payload.target_url_override,
            authorized_target_confirmed=payload.authorized_target_confirmed,
        )
        return store.get_doc("verification_runs", run_id, project["user_id"])

    background_tasks.add_task(
        execute_verification_run,
        store,
        project,
        run_id,
        selected,
        payload.target_url_override,
        payload.authorized_target_confirmed,
    )
    return run_doc


@router.get("/projects/{project_id}/runs", response_model=List[VerificationRunRecord])
def list_runs(
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    return store.list_docs("verification_runs", project["user_id"], project_id=project["id"])


@router.get("/projects/{project_id}/runs/{run_id}", response_model=VerificationRunRecord)
def get_run(
    run_id: str,
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    run_doc = store.get_doc("verification_runs", run_id, project["user_id"])
    if not run_doc or run_doc.get("project_id") != project["id"]:
        raise HTTPException(status_code=404, detail="Verification run not found.")
    return run_doc


@router.get("/projects/{project_id}/runs/{run_id}/results", response_model=List[VerificationResultRecord])
def get_run_results(
    run_id: str,
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    return store.list_docs("verification_results", project["user_id"], project_id=project["id"], run_id=run_id)


@router.get("/projects/{project_id}/runs/{run_id}/evidence", response_model=List[EvidenceRecord])
def get_run_evidence(
    run_id: str,
    category: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    records = store.list_docs("evidence_records", project["user_id"], project_id=project["id"], run_id=run_id)
    if category:
        records = [r for r in records if r["category"] == category]
    if status_filter:
        records = [r for r in records if r["status"] == status_filter]
    return records


@router.get("/projects/{project_id}/compare", response_model=RunComparisonResponse)
def compare_project_runs(
    baseline_run_id: str = Query(...),
    current_run_id: str = Query(...),
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    base = store.get_doc("verification_runs", baseline_run_id, project["user_id"])
    curr = store.get_doc("verification_runs", current_run_id, project["user_id"])
    if not base or not curr or base.get("project_id") != project["id"] or curr.get("project_id") != project["id"]:
        raise HTTPException(status_code=404, detail="One or both verification runs were not found for this project.")

    base_ev = store.list_docs("evidence_records", project["user_id"], project_id=project["id"], run_id=baseline_run_id)
    curr_ev = store.list_docs("evidence_records", project["user_id"], project_id=project["id"], run_id=current_run_id)
    return compare_runs(project["id"], base, curr, base_ev, curr_ev)


@router.get("/recommendations", response_model=List[RecommendationRecord])
def list_all_recommendations(
    project_id: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    user: Dict[str, Any] = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    recs = store.list_docs("recommendations", user["uid"], project_id=project_id)
    if severity:
        recs = [r for r in recs if r["severity"] == severity]
    if category:
        recs = [r for r in recs if r["category"] == category]
    if status_filter:
        recs = [r for r in recs if r["status"] == status_filter]
    recs.sort(key=lambda r: (r.get("created_at", ""), -r.get("priority_rank", 999)), reverse=True)
    return recs


@router.get("/projects/{project_id}/recommendations", response_model=List[RecommendationRecord])
def list_project_recommendations(
    run_id: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    recs = store.list_docs("recommendations", project["user_id"], project_id=project["id"], run_id=run_id)
    if severity:
        recs = [r for r in recs if r["severity"] == severity]
    if category:
        recs = [r for r in recs if r["category"] == category]
    recs.sort(key=lambda r: r.get("priority_rank", 999))
    return recs


@router.patch("/recommendations/{rec_id}/status", response_model=RecommendationRecord)
def update_recommendation_status(
    rec_id: str,
    new_status: str = Query(..., pattern="^(open|in_progress|resolved)$"),
    user: Dict[str, Any] = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    rec = store.get_doc("recommendations", rec_id, user["uid"])
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found.")
    rec["status"] = new_status
    return store.put_doc("recommendations", rec_id, user["uid"], rec, project_id=rec["project_id"])
