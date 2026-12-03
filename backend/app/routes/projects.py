"""Project, requirement, file upload, and sample workspace endpoints."""
import uuid
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.models.domain import ALL_ENGINES
from app.routes.deps import get_current_user, get_owned_project
from app.schemas.api import (
    ProjectCreate,
    ProjectRecord,
    ProjectUpdate,
    RequirementCreate,
    RequirementRecord,
    RequirementUpdate,
)
from app.services.assistant_service import classify_project_domain
from app.services.firebase_service import DataStore, get_store, utc_now_iso
from app.services.storage_service import (
    clear_project_workspace,
    list_workspace_files,
    load_sample_into_workspace,
    save_uploaded_files,
)

router = APIRouter(prefix="/api/projects", tags=["Projects & Requirements"])


@router.get("", response_model=List[ProjectRecord])
def list_projects(
    user: Dict[str, Any] = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    """List all projects owned by the authenticated user."""
    return store.list_docs("projects", user["uid"])


@router.post("", response_model=ProjectRecord, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    user: Dict[str, Any] = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    """Create a new verification project with context classification."""
    now = utc_now_iso()
    proj_id = f"prj_{uuid.uuid4().hex[:12]}"
    category = classify_project_domain(payload.description, payload.intended_users, payload.tech_stack)
    record = {
        "id": proj_id,
        "user_id": user["uid"],
        "name": payload.name.strip(),
        "description": payload.description.strip(),
        "intended_users": payload.intended_users.strip(),
        "tech_stack": [t.strip() for t in payload.tech_stack if t.strip()],
        "target_url": payload.target_url.strip() if payload.target_url else None,
        "authorized_target_confirmed": payload.authorized_target_confirmed,
        "selected_engines": list(ALL_ENGINES),
        "detected_category": category,
        "source_files_count": 0,
        "source_label": "none",
        "latest_run_id": None,
        "created_at": now,
        "updated_at": now,
    }
    return store.put_doc("projects", proj_id, user["uid"], record)


@router.get("/{project_id}", response_model=ProjectRecord)
def get_project(project: Dict[str, Any] = Depends(get_owned_project)):
    """Retrieve a single owned project."""
    return project


@router.patch("/{project_id}", response_model=ProjectRecord)
def update_project(
    payload: ProjectUpdate,
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    """Update project metadata and re-classify context if description/stack changed."""
    updated = dict(project)
    if payload.name is not None:
        updated["name"] = payload.name.strip()
    if payload.description is not None:
        updated["description"] = payload.description.strip()
    if payload.intended_users is not None:
        updated["intended_users"] = payload.intended_users.strip()
    if payload.tech_stack is not None:
        updated["tech_stack"] = [t.strip() for t in payload.tech_stack if t.strip()]
    if payload.target_url is not None:
        updated["target_url"] = payload.target_url.strip() or None
    if payload.authorized_target_confirmed is not None:
        updated["authorized_target_confirmed"] = payload.authorized_target_confirmed
    if payload.selected_engines is not None:
        updated["selected_engines"] = [e.value for e in payload.selected_engines]

    updated["detected_category"] = classify_project_domain(
        updated["description"], updated["intended_users"], updated["tech_stack"]
    )
    updated["updated_at"] = utc_now_iso()
    return store.put_doc("projects", project["id"], project["user_id"], updated)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    """Delete an owned project and all associated records and uploaded files."""
    clear_project_workspace(project["id"], store.settings)
    store.delete_project_cascade(project["id"], project["user_id"])
    return None


@router.get("/{project_id}/files")
def list_project_files(
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    """List source files currently staged in the project's verification workspace."""
    return {"project_id": project["id"], "files": list_workspace_files(project["id"], store.settings)}


@router.post("/{project_id}/upload")
async def upload_project_source(
    files: List[UploadFile] = File(...),
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    """Safely upload source files or a ZIP archive for static and isolated test verification."""
    info = await save_uploaded_files(project["id"], files, store.settings)
    updated = dict(project)
    updated["source_files_count"] = info["count"]
    updated["source_label"] = "uploaded_snapshot"
    updated["updated_at"] = utc_now_iso()
    store.put_doc("projects", project["id"], project["user_id"], updated)
    return {"project_id": project["id"], "files": info["files"], "count": info["count"]}


@router.post("/{project_id}/load-sample/{variant}")
def load_sample_project(
    variant: str,
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    """Load one of the clearly labelled built-in demonstration codebases ('flawed' or 'fixed')."""
    if variant not in {"flawed", "fixed"}:
        raise HTTPException(status_code=400, detail="Sample variant must be 'flawed' or 'fixed'.")
    info = load_sample_into_workspace(project["id"], variant, store.settings)
    updated = dict(project)
    updated["source_files_count"] = info["count"]
    updated["source_label"] = info["label"]
    updated["updated_at"] = utc_now_iso()
    store.put_doc("projects", project["id"], project["user_id"], updated)
    return {"project_id": project["id"], "variant": variant, "files": info["files"], "count": info["count"]}


# ------------------------------------------------------------------
# Project Requirements
# ------------------------------------------------------------------
@router.get("/{project_id}/requirements", response_model=List[RequirementRecord])
def list_requirements(
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    return store.list_docs("project_requirements", project["user_id"], project_id=project["id"])


@router.post("/{project_id}/requirements", response_model=RequirementRecord, status_code=201)
def create_requirement(
    payload: RequirementCreate,
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    now = utc_now_iso()
    req_id = f"req_{uuid.uuid4().hex[:12]}"
    rec = {
        "id": req_id,
        "project_id": project["id"],
        "user_id": project["user_id"],
        "title": payload.title.strip(),
        "description": payload.description.strip(),
        "req_type": payload.req_type.value,
        "priority": payload.priority.value,
        "expected_behavior": payload.expected_behavior.strip(),
        "linked_engines": [e.value for e in payload.linked_engines],
        "verification_status": "untested",
        "evidence_ids": [],
        "created_at": now,
        "updated_at": now,
    }
    return store.put_doc("project_requirements", req_id, project["user_id"], rec, project_id=project["id"])


@router.patch("/{project_id}/requirements/{req_id}", response_model=RequirementRecord)
def update_requirement(
    req_id: str,
    payload: RequirementUpdate,
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    existing = store.get_doc("project_requirements", req_id, project["user_id"])
    if not existing or existing.get("project_id") != project["id"]:
        raise HTTPException(status_code=404, detail="Requirement not found.")
    updated = dict(existing)
    if payload.title is not None:
        updated["title"] = payload.title.strip()
    if payload.description is not None:
        updated["description"] = payload.description.strip()
    if payload.req_type is not None:
        updated["req_type"] = payload.req_type.value
    if payload.priority is not None:
        updated["priority"] = payload.priority.value
    if payload.expected_behavior is not None:
        updated["expected_behavior"] = payload.expected_behavior.strip()
    if payload.linked_engines is not None:
        updated["linked_engines"] = [e.value for e in payload.linked_engines]
    updated["updated_at"] = utc_now_iso()
    return store.put_doc("project_requirements", req_id, project["user_id"], updated, project_id=project["id"])


@router.delete("/{project_id}/requirements/{req_id}", status_code=204)
def delete_requirement(
    req_id: str,
    project: Dict[str, Any] = Depends(get_owned_project),
    store: DataStore = Depends(get_store),
):
    existing = store.get_doc("project_requirements", req_id, project["user_id"])
    if not existing or existing.get("project_id") != project["id"]:
        raise HTTPException(status_code=404, detail="Requirement not found.")
    store.delete_doc("project_requirements", req_id, project["user_id"])
    return None
