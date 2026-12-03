"""Domain models and shared constants for VERIFLOW."""
from enum import Enum


class EngineCategory(str, Enum):
    CODE_QUALITY = "code_quality"
    SECURITY = "security"
    EFFICIENCY = "efficiency"
    TESTING = "testing"
    ACCESSIBILITY = "accessibility"
    ALIGNMENT = "alignment"


class VerificationStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    SKIPPED = "SKIPPED"
    ERROR = "ERROR"


class SeverityLevel(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class RunState(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class RequirementType(str, Enum):
    FUNCTIONAL = "functional"
    NON_FUNCTIONAL = "non_functional"


class RequirementPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


ALL_ENGINES = [e.value for e in EngineCategory]
