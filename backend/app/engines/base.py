"""Shared structures and helpers for VERIFLOW's six verification engines."""
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.models.domain import SeverityLevel, VerificationStatus
from app.services.firebase_service import utc_now_iso

IGNORED_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "venv", "dist", "build"}


@dataclass
class CheckEvidence:
    category: str
    check_name: str
    expected_result: str
    actual_result: str
    status: VerificationStatus
    severity: SeverityLevel
    reproduction_guidance: str
    recommended_remediation: str
    duration_ms: float = 0.0
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    evidence_reference: str = ""
    measurement: Dict[str, Any] = field(default_factory=dict)
    is_simulated: bool = False

    def to_record(self, run_id: str, project_id: str, user_id: str) -> Dict[str, Any]:
        ev_id = f"ev_{uuid.uuid4().hex[:14]}"
        ver_id = f"ver_{self.category[:4].upper()}_{uuid.uuid4().hex[:8].upper()}"
        ref = self.evidence_reference or (
            f"{self.file_path}:{self.line_number}" if self.file_path and self.line_number else (self.file_path or self.check_name)
        )
        return {
            "id": ev_id,
            "verification_id": ver_id,
            "run_id": run_id,
            "project_id": project_id,
            "user_id": user_id,
            "category": self.category,
            "check_name": self.check_name,
            "timestamp": utc_now_iso(),
            "expected_result": self.expected_result,
            "actual_result": self.actual_result,
            "status": self.status.value,
            "duration_ms": round(self.duration_ms, 2),
            "evidence_reference": ref,
            "severity": self.severity.value,
            "reproduction_guidance": self.reproduction_guidance,
            "recommended_remediation": self.recommended_remediation,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "measurement": self.measurement,
            "is_simulated": self.is_simulated,
        }


@dataclass
class EngineRunOutput:
    category: str
    status: VerificationStatus
    summary: str
    duration_ms: float
    checks: List[CheckEvidence]
    metrics: Dict[str, Any] = field(default_factory=dict)


def collect_source_files(workspace: Path) -> List[Path]:
    """Return sorted regular files in workspace excluding ignored directories."""
    if not workspace.exists():
        return []
    files: List[Path] = []
    for path in sorted(workspace.rglob("*")):
        if not path.is_file():
            continue
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        files.append(path)
    return files


def aggregate_status(checks: List[CheckEvidence]) -> VerificationStatus:
    statuses = {c.status for c in checks}
    if VerificationStatus.ERROR in statuses:
        return VerificationStatus.ERROR
    if VerificationStatus.FAIL in statuses:
        return VerificationStatus.FAIL
    if statuses == {VerificationStatus.SKIPPED} or not checks:
        return VerificationStatus.SKIPPED
    return VerificationStatus.PASS


class Timer:
    def __init__(self) -> None:
        self._start = time.perf_counter()

    def elapsed_ms(self) -> float:
        return (time.perf_counter() - self._start) * 1000.0
