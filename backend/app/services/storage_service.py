"""Safe file upload, ZIP extraction, path traversal protection, and secret redaction."""
import io
import re
import shutil
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException, UploadFile, status

from app.config import Settings, get_settings

ALLOWED_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".html",
    ".htm",
    ".css",
    ".scss",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".md",
    ".txt",
    ".sql",
    ".env.example",
    ".cfg",
    ".ini",
}

ALLOWED_FILENAMES = {
    "requirements.txt",
    "package.json",
    "pyproject.toml",
    "Dockerfile",
    ".env.example",
    "README.md",
}

SECRET_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("OpenAI/Stripe-style secret key", re.compile(r"\b(sk_(?:live|test)_[A-Za-z0-9_]{12,})\b")),
    ("AWS Access Key ID", re.compile(r"\b(AKIA[0-9A-Z]{16})\b")),
    ("Google API Key", re.compile(r"\b(AIza[0-9A-Za-z\-_]{20,})\b")),
    ("GitHub Token", re.compile(r"\b(gh[pousr]_[A-Za-z0-9_]{20,})\b")),
    (
        "Hardcoded Secret Assignment",
        re.compile(
            r"""(?i)\b(?:api_key|secret_key|signing_secret|jwt_secret|password|db_password|private_key)\s*=\s*["']([^"'\n]{8,})["']"""
        ),
    ),
]


def redact_secret(value: str) -> str:
    """Mask secret literals so raw credentials are never stored or returned."""
    if len(value) <= 8:
        return "****"
    return f"{value[:4]}****{value[-4:]}"


def redact_text_secrets(text: str) -> str:
    """Redact any matching secret literals inside a text block."""
    cleaned = text
    for _, pattern in SECRET_PATTERNS:
        cleaned = pattern.sub(lambda m: m.group(0).replace(m.group(1), redact_secret(m.group(1))), cleaned)
    return cleaned


def _is_allowed_filename(rel_path: str) -> bool:
    name = Path(rel_path).name
    if name in ALLOWED_FILENAMES:
        return True
    suffix = Path(rel_path).suffix.lower()
    return suffix in ALLOWED_EXTENSIONS


def _safe_resolve_child(root: Path, rel_path: str) -> Path:
    normalized = rel_path.replace("\\", "/").lstrip("/")
    if not normalized or normalized.startswith("..") or "/../" in normalized:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsafe path rejected: {rel_path}",
        )
    candidate = (root / normalized).resolve()
    root_resolved = root.resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Path traversal attempt rejected: {rel_path}",
        ) from exc
    return candidate


def get_project_workspace_dir(project_id: str, settings: Optional[Settings] = None) -> Path:
    cfg = settings or get_settings()
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "", project_id)
    if not safe_id:
        raise HTTPException(status_code=400, detail="Invalid project identifier.")
    target = (cfg.uploads_path / safe_id).resolve()
    target.relative_to(cfg.uploads_path.resolve())
    target.mkdir(parents=True, exist_ok=True)
    return target


def clear_project_workspace(project_id: str, settings: Optional[Settings] = None) -> None:
    cfg = settings or get_settings()
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "", project_id)
    if not safe_id:
        return
    target = (cfg.uploads_path / safe_id).resolve()
    if target.exists():
        shutil.rmtree(target, ignore_errors=True)


async def save_uploaded_files(
    project_id: str,
    files: List[UploadFile],
    settings: Optional[Settings] = None,
) -> Dict[str, object]:
    """Validate and safely store uploaded source files or ZIP archives."""
    cfg = settings or get_settings()
    if not files:
        raise HTTPException(status_code=400, detail="No files were provided.")

    workspace = get_project_workspace_dir(project_id, cfg)
    # Reset workspace cleanly per upload snapshot
    shutil.rmtree(workspace, ignore_errors=True)
    workspace.mkdir(parents=True, exist_ok=True)

    saved_files: List[str] = []
    total_bytes = 0

    for upload in files:
        raw_name = upload.filename or ""
        if not raw_name:
            raise HTTPException(status_code=400, detail="Uploaded file is missing a filename.")

        content = await upload.read()
        total_bytes += len(content)
        if len(content) > cfg.max_upload_bytes or total_bytes > cfg.max_zip_uncompressed_bytes:
            shutil.rmtree(workspace, ignore_errors=True)
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Upload exceeds maximum allowed size ({cfg.max_upload_size_mb} MB per file / {cfg.max_zip_uncompressed_mb} MB total).",
            )

        if raw_name.lower().endswith(".zip"):
            try:
                zf = zipfile.ZipFile(io.BytesIO(content))
            except zipfile.BadZipFile as exc:
                shutil.rmtree(workspace, ignore_errors=True)
                raise HTTPException(status_code=400, detail="Corrupted or invalid ZIP archive.") from exc

            with zf:
                members = [m for m in zf.infolist() if not m.is_dir()]
                if len(members) > cfg.max_zip_files:
                    shutil.rmtree(workspace, ignore_errors=True)
                    raise HTTPException(
                        status_code=400,
                        detail=f"ZIP archive contains {len(members)} files (limit: {cfg.max_zip_files}).",
                    )
                uncompressed = sum(m.file_size for m in members)
                if uncompressed > cfg.max_zip_uncompressed_bytes:
                    shutil.rmtree(workspace, ignore_errors=True)
                    raise HTTPException(
                        status_code=400,
                        detail=f"Uncompressed ZIP size exceeds {cfg.max_zip_uncompressed_mb} MB limit.",
                    )
                for member in members:
                    # Reject symlinks inside ZIP (Unix mode 0120000)
                    if (member.external_attr >> 16) & 0o170000 == 0o120000:
                        shutil.rmtree(workspace, ignore_errors=True)
                        raise HTTPException(status_code=400, detail="Symbolic links in ZIP archives are prohibited.")
                    if any(part in ("node_modules", ".git", "__pycache__", ".venv", "venv") for part in Path(member.filename).parts):
                        continue
                    if not _is_allowed_filename(member.filename):
                        continue
                    dest = _safe_resolve_child(workspace, member.filename)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(member, "r") as src:
                        data = src.read(cfg.max_upload_bytes + 1)
                        if len(data) > cfg.max_upload_bytes:
                            raise HTTPException(status_code=400, detail=f"Extracted file {member.filename} exceeds size limit.")
                        dest.write_bytes(data)
                    saved_files.append(str(dest.relative_to(workspace)).replace("\\", "/"))
        else:
            if not _is_allowed_filename(raw_name):
                shutil.rmtree(workspace, ignore_errors=True)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File type not permitted for verification upload: {raw_name}",
                )
            dest = _safe_resolve_child(workspace, raw_name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
            saved_files.append(str(dest.relative_to(workspace)).replace("\\", "/"))

    if not saved_files:
        raise HTTPException(
            status_code=400,
            detail="No supported source files were found in the upload.",
        )

    return {"files": sorted(saved_files), "count": len(saved_files), "workspace": str(workspace)}


def load_sample_into_workspace(
    project_id: str,
    variant: str,
    settings: Optional[Settings] = None,
) -> Dict[str, object]:
    """Copy a labelled built-in sample project into the project's verification workspace."""
    cfg = settings or get_settings()
    samples_root = Path(__file__).resolve().parents[3] / "samples"
    folder_map = {
        "flawed": samples_root / "student-exam-app-flawed",
        "fixed": samples_root / "student-exam-app-fixed",
    }
    src_dir = folder_map.get(variant)
    if not src_dir or not src_dir.exists():
        raise HTTPException(status_code=404, detail=f"Sample variant '{variant}' not found.")

    workspace = get_project_workspace_dir(project_id, cfg)
    shutil.rmtree(workspace, ignore_errors=True)
    workspace.mkdir(parents=True, exist_ok=True)

    copied: List[str] = []
    for path in sorted(src_dir.rglob("*")):
        if path.is_file():
            rel = path.relative_to(src_dir)
            dest = workspace / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)
            copied.append(str(rel).replace("\\", "/"))

    return {"files": copied, "count": len(copied), "label": f"sample:{variant}"}


def list_workspace_files(project_id: str, settings: Optional[Settings] = None) -> List[Dict[str, object]]:
    workspace = get_project_workspace_dir(project_id, settings)
    items: List[Dict[str, object]] = []
    for path in sorted(workspace.rglob("*")):
        if path.is_file():
            items.append(
                {
                    "path": str(path.relative_to(workspace)).replace("\\", "/"),
                    "size_bytes": path.stat().st_size,
                }
            )
    return items
