"""Context-aware Assistant and Evidence-Backed Reports endpoints."""
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException

from app.routes.deps import get_owned_project
from app.schemas.api import (
    AssistantMessageRecord,
    AssistantMessageRequest,
    ReportCreateRequest,
    ReportRecord,
)
from app.services.assistant_service import build_context_analysis, generate_assistant_reply
from app.services.firebase_service import DataStore, get_store, utc_now_iso
from app.services.proof_service import generate_report_record

router = APIRouter(prefix="/api/projects/{project_id}", tags=["Assistant & Reports"])


def _load_project_context(project: Dict[str, Any], store: DataStore, run_id: Optional[str] = None):
    user_id = project["user_id"]
    pid = project["id"]
    requirements = store.list_docs("project_requirements", user_id, project_id=pid)
    runs = store.list_docs("verification_runs", user_id, project_id=pid)
    completed = [r for r in runs if r.get("state") == "completed"]
    latest_run = None
    previous_run = None
    if run_id:
        latest_run = next((r for r in runs if r["id"] == run_id), None)
    if not latest_run and completed:
        latest_run = completed[0]
    if latest_run and len(completed) >= 2:
        others = [r for r in completed if r["id"] != latest_run["id"]]
        previous_run = others[0] if others else None

    evidence = (
        store.list_docs("evidence_records", user_id, project_id=pid, run_id=latest_run["id"])
        if latest_run
        else []
    )
    recs = (
        store.list_docs("recommendations", user_id, project_id=pid, run_id=latest_run["id"])
        if latest_run
        else []
    )
    recs.sort(key=lambda r: r.get("priority_rank", 999))
    return requirements, latest_run, previous_run, evidence, recs


@router.get("/assistant/context")
def get_assistant_context(
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    """Return intelligent project classification, risks, verification plan, and coverage gaps."""
    requirements, latest_run, previous_run, evidence, recs = _load_project_context(project, store)
    return build_context_analysis(project, requirements, latest_run, previous_run, evidence, recs)


@router.get("/assistant/messages", response_model=List[AssistantMessageRecord])
def list_assistant_messages(
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    msgs = store.list_docs("assistant_conversations", project["user_id"], project_id=project["id"])
    msgs.sort(key=lambda m: m.get("created_at", ""))
    return msgs


@router.post("/assistant/messages", response_model=List[AssistantMessageRecord])
def post_assistant_message(
    payload: AssistantMessageRequest,
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    """Submit a question to the context-aware assistant and persist both user and assistant messages."""
    user_msg = {
        "id": f"msg_{uuid.uuid4().hex[:14]}",
        "project_id": project["id"],
        "user_id": project["user_id"],
        "role": "user",
        "content": payload.message.strip(),
        "mode": "user_input",
        "analysis_snapshot": {},
        "created_at": utc_now_iso(),
    }
    store.put_doc("assistant_conversations", user_msg["id"], project["user_id"], user_msg, project_id=project["id"])

    requirements, latest_run, previous_run, evidence, recs = _load_project_context(
        project, store, run_id=payload.run_id
    )
    reply = generate_assistant_reply(
        user_message=payload.message,
        project=project,
        requirements=requirements,
        latest_run=latest_run,
        previous_run=previous_run,
        evidence=evidence,
        recommendations=recs,
    )
    store.put_doc("assistant_conversations", reply["id"], project["user_id"], reply, project_id=project["id"])
    return [user_msg, reply]


@router.get("/reports", response_model=List[ReportRecord])
def list_reports(
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    return store.list_docs("reports", project["user_id"], project_id=project["id"])


@router.post("/reports", response_model=ReportRecord, status_code=201)
def create_report(
    payload: ReportCreateRequest,
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    """Generate and persist a downloadable evidence-backed verification report."""
    requirements, latest_run, _, evidence, recs = _load_project_context(
        project, store, run_id=payload.run_id
    )
    if not latest_run:
        raise HTTPException(
            status_code=400,
            detail="Cannot export report before at least one verification run has been executed.",
        )
    results = store.list_docs(
        "verification_results", project["user_id"], project_id=project["id"], run_id=latest_run["id"]
    )
    title = payload.title or f"{project['name']} — Verification Proof Report ({latest_run['run_label']})"
    report = generate_report_record(
        project=project,
        run=latest_run,
        results=results,
        evidence=evidence,
        recommendations=recs,
        requirements=requirements,
        report_format=payload.format,
        title=title,
        challenge_vertical=store.settings.challenge_vertical,
    )
    return store.put_doc("reports", report["id"], project["user_id"], report, project_id=project["id"])


@router.get("/reports/{report_id}", response_model=ReportRecord)
def get_report(
    report_id: str,
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    rep = store.get_doc("reports", report_id, project["user_id"])
    if not rep or rep.get("project_id") != project["id"]:
        raise HTTPException(status_code=404, detail="Report not found.")
    return rep


@router.delete("/reports/{report_id}", status_code=204)
def delete_report(
    report_id: str,
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    rep = store.get_doc("reports", report_id, project["user_id"])
    if not rep or rep.get("project_id") != project["id"]:
        raise HTTPException(status_code=404, detail="Report not found.")
    store.delete_doc("reports", report_id, project["user_id"])
    return None
