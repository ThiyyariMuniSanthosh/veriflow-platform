"""VERIFLOW FastAPI application entrypoint."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.routes import assistant_reports, auth, projects, verification
from app.services.firebase_service import get_store, utc_now_iso

settings = get_settings()

app = FastAPI(
    title="VERIFLOW API",
    description="Intelligent Software Verification & Proof Platform — Don't Just Build Software. Prove It Works.",
    version="1.0.0",
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware, requests_per_minute=settings.rate_limit_per_minute)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(verification.router)
app.include_router(assistant_reports.router)


@app.get("/api/health", tags=["System"])
def health_check():
    """Return service status, persistence/auth mode, and active configuration flags."""
    store = get_store()
    return {
        "status": "ok",
        "service": "VERIFLOW",
        "tagline": "Don't Just Build Software. Prove It Works.",
        "persistence_mode": store.mode,
        "firebase_configured": settings.firebase_configured,
        "assistant_mode": "gemini_ai_assisted" if settings.gemini_configured else "local_context_rules_engine",
        "challenge_vertical": settings.challenge_vertical,
        "timestamp": utc_now_iso(),
    }
