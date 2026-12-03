"""Authentication and user profile endpoints."""
from typing import Any, Dict

from fastapi import APIRouter, Depends

from app.routes.deps import get_current_user
from app.schemas.api import AuthResponse, LoginRequest, RegisterRequest, UpdateUserRequest, UserProfile
from app.services.firebase_service import DataStore, get_store, utc_now_iso

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=201)
def register(payload: RegisterRequest, store: DataStore = Depends(get_store)):
    """Register a new user in Local Verified Mode (Firebase mode uses client SDK)."""
    return store.register_local_user(payload.email, payload.password, payload.display_name)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, store: DataStore = Depends(get_store)):
    """Authenticate an existing user in Local Verified Mode."""
    return store.login_local_user(payload.email, payload.password)


@router.get("/me", response_model=UserProfile)
def get_me(user: Dict[str, Any] = Depends(get_current_user)):
    """Verify Bearer token and return the authenticated user's profile."""
    return user


@router.patch("/me", response_model=UserProfile)
def update_me(
    payload: UpdateUserRequest,
    user: Dict[str, Any] = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    """Update authenticated user's profile metadata."""
    updated = dict(user)
    if payload.display_name is not None:
        updated["display_name"] = payload.display_name.strip()
    if payload.organization is not None:
        updated["organization"] = payload.organization.strip()
    updated["updated_at"] = utc_now_iso()
    store.put_doc("users", user["uid"], user["uid"], updated)
    return updated
