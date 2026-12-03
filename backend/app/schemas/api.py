"""Pydantic request and response schemas for VERIFLOW REST APIs."""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field

from app.models.domain import (
    EngineCategory,
    RequirementPriority,
    RequirementType,
    RunState,
    SeverityLevel,
    VerificationStatus,
)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=2, max_length=80)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserProfile(BaseModel):
    uid: str
    email: str
    display_name: str
    auth_mode: str
    created_at: str
    role: str = "developer"
    organization: str = ""


class UpdateUserRequest(BaseModel):
    display_name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    organization: Optional[str] = Field(default=None, max_length=100)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfile


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=10, max_length=4000)
    intended_users: str = Field(min_length=2, max_length=500)
    tech_stack: List[str] = Field(default_factory=list, max_length=25)
    target_url: Optional[str] = Field(default=None, max_length=500)
    authorized_target_confirmed: bool = False


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, min_length=10, max_length=4000)
    intended_users: Optional[str] = Field(default=None, min_length=2, max_length=500)
    tech_stack: Optional[List[str]] = Field(default=None, max_length=25)
    target_url: Optional[str] = Field(default=None, max_length=500)
    authorized_target_confirmed: Optional[bool] = None
    selected_engines: Optional[List[EngineCategory]] = None


class ProjectRecord(BaseModel):
    id: str
    user_id: str
    name: str
    description: str
    intended_users: str
    tech_stack: List[str]
    target_url: Optional[str] = None
    authorized_target_confirmed: bool = False
    selected_engines: List[str]
    detected_category: str
    source_files_count: int = 0
    source_label: str = "none"
    latest_run_id: Optional[str] = None
    created_at: str
    updated_at: str


class RequirementCreate(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=5, max_length=2000)
    req_type: RequirementType = RequirementType.FUNCTIONAL
    priority: RequirementPriority = RequirementPriority.HIGH
    expected_behavior: str = Field(min_length=3, max_length=1000)
    linked_engines: List[EngineCategory] = Field(default_factory=list)


class RequirementUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=160)
    description: Optional[str] = Field(default=None, min_length=5, max_length=2000)
    req_type: Optional[RequirementType] = None
    priority: Optional[RequirementPriority] = None
    expected_behavior: Optional[str] = Field(default=None, min_length=3, max_length=1000)
    linked_engines: Optional[List[EngineCategory]] = None


class RequirementRecord(BaseModel):
    id: str
    project_id: str
    user_id: str
    title: str
    description: str
    req_type: RequirementType
    priority: RequirementPriority
    expected_behavior: str
    linked_engines: List[str]
    verification_status: str = "untested"
    evidence_ids: List[str] = Field(default_factory=list)
    created_at: str
    updated_at: str


class StartVerificationRequest(BaseModel):
    engines: List[EngineCategory] = Field(default_factory=list)
    run_label: Optional[str] = Field(default=None, max_length=100)
    target_url_override: Optional[str] = Field(default=None, max_length=500)
    authorized_target_confirmed: bool = False


class EvidenceRecord(BaseModel):
    id: str
    verification_id: str
    run_id: str
    project_id: str
    user_id: str
    category: str
    check_name: str
    timestamp: str
    expected_result: str
    actual_result: str
    status: VerificationStatus
    duration_ms: float
    evidence_reference: str
    severity: SeverityLevel
    reproduction_guidance: str
    recommended_remediation: str
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    previous_status: Optional[str] = None
    previous_run_id: Optional[str] = None
    measurement: Dict[str, Any] = Field(default_factory=dict)
    is_simulated: bool = False


class VerificationResultRecord(BaseModel):
    id: str
    run_id: str
    project_id: str
    user_id: str
    category: str
    status: VerificationStatus
    summary: str
    duration_ms: float
    passed_count: int
    failed_count: int
    skipped_count: int
    error_count: int
    metrics: Dict[str, Any] = Field(default_factory=dict)
    created_at: str


class VerificationRunRecord(BaseModel):
    id: str
    project_id: str
    user_id: str
    run_label: str
    state: RunState
    selected_engines: List[str]
    source_label: str
    started_at: str
    completed_at: Optional[str] = None
    total_duration_ms: float = 0.0
    passed_checks: int = 0
    failed_checks: int = 0
    skipped_checks: int = 0
    error_checks: int = 0
    requirement_coverage_pct: float = 0.0
    previous_run_id: Optional[str] = None
    error_message: Optional[str] = None


class RecommendationRecord(BaseModel):
    id: str
    project_id: str
    run_id: str
    user_id: str
    title: str
    category: str
    severity: SeverityLevel
    likelihood: str
    impact: str
    priority_rank: int
    priority_rationale: str
    what_is_wrong: str
    why_it_matters: str
    related_requirement: str
    supporting_evidence_ids: List[str]
    suggested_correction: str
    how_to_verify: str
    status: str = "open"
    created_at: str


class RunComparisonResponse(BaseModel):
    project_id: str
    baseline_run: VerificationRunRecord
    current_run: VerificationRunRecord
    deltas: Dict[str, Any]
    check_diffs: List[Dict[str, Any]]


class ReportCreateRequest(BaseModel):
    run_id: Optional[str] = None
    title: Optional[str] = Field(default=None, max_length=160)
    format: str = Field(default="json", pattern="^(json|markdown|html)$")


class ReportRecord(BaseModel):
    id: str
    project_id: str
    run_id: str
    user_id: str
    title: str
    format: str
    content: str
    summary: Dict[str, Any]
    created_at: str


class AssistantMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    run_id: Optional[str] = None


class AssistantMessageRecord(BaseModel):
    id: str
    project_id: str
    user_id: str
    role: str
    content: str
    mode: str
    analysis_snapshot: Dict[str, Any] = Field(default_factory=dict)
    created_at: str
