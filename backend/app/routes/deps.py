"""Shared route dependencies for authentication and ownership verification."""
from typing import Any, Dict, Optional

from fastapi import Depends, Header, HTTPException, status

from app.services.firebase_service import DataStore, get_store


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    store: DataStore = Depends(get_store),
) -> Dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or malformed Authorization Bearer header.",
        )
    token = authorization.split(" ", 1)[1].strip()
    return store.verify_bearer_token(token)


def get_owned_project(
    project_id: str,
    user: Dict[str, Any] = Depends(get_current_user),
    store: DataStore = Depends(get_store),
) -> Dict[str, Any]:
    project = store.get_doc("projects", project_id, user["uid"])
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project
