export type EngineCategory =
  | "code_quality"
  | "security"
  | "efficiency"
  | "testing"
  | "accessibility"
  | "alignment";

export type VerificationStatus = "PASS" | "FAIL" | "SKIPPED" | "ERROR";
export type SeverityLevel = "critical" | "high" | "medium" | "low" | "info";
export type RunState = "queued" | "running" | "completed" | "failed";

export interface UserProfile {
  uid: string;
  email: string;
  display_name: string;
  auth_mode: string;
  created_at: string;
  role: string;
  organization: string;
}

export interface HealthInfo {
  status: string;
  service: string;
  tagline: string;
  persistence_mode: string;
  firebase_configured: boolean;
  assistant_mode: string;
  challenge_vertical: string;
  timestamp: string;
}

export interface ProjectRecord {
  id: string;
  user_id: string;
  name: string;
  description: string;
  intended_users: string;
  tech_stack: string[];
  target_url?: string | null;
  authorized_target_confirmed: boolean;
  selected_engines: EngineCategory[];
  detected_category: string;
  source_files_count: number;
  source_label: string;
  latest_run_id?: string | null;
  created_at: string;
  updated_at: string;
}

export interface RequirementRecord {
  id: string;
  project_id: string;
  user_id: string;
  title: string;
  description: string;
  req_type: "functional" | "non_functional";
  priority: "critical" | "high" | "medium" | "low";
  expected_behavior: string;
  linked_engines: EngineCategory[];
  verification_status: "untested" | "verified" | "failing";
  evidence_ids: string[];
  created_at: string;
  updated_at: string;
}

export interface VerificationRunRecord {
  id: string;
  project_id: string;
  user_id: string;
  run_label: string;
  state: RunState;
  selected_engines: EngineCategory[];
  source_label: string;
  started_at: string;
  completed_at?: string | null;
  total_duration_ms: number;
  passed_checks: number;
  failed_checks: number;
  skipped_checks: number;
  error_checks: number;
  requirement_coverage_pct: number;
  previous_run_id?: string | null;
  error_message?: string | null;
}

export interface VerificationResultRecord {
  id: string;
  run_id: string;
  project_id: string;
  user_id: string;
  category: EngineCategory;
  status: VerificationStatus;
  summary: string;
  duration_ms: number;
  passed_count: number;
  failed_count: number;
  skipped_count: number;
  error_count: number;
  metrics: Record<string, unknown>;
  created_at: string;
}

export interface EvidenceRecord {
  id: string;
  verification_id: string;
  run_id: string;
  project_id: string;
  user_id: string;
  category: EngineCategory;
  check_name: string;
  timestamp: string;
  expected_result: string;
  actual_result: string;
  status: VerificationStatus;
  duration_ms: number;
  evidence_reference: string;
  severity: SeverityLevel;
  reproduction_guidance: string;
  recommended_remediation: string;
  file_path?: string | null;
  line_number?: number | null;
  previous_status?: string | null;
  previous_run_id?: string | null;
  measurement: Record<string, unknown>;
  is_simulated: boolean;
}

export interface RecommendationRecord {
  id: string;
  project_id: string;
  run_id: string;
  user_id: string;
  title: string;
  category: EngineCategory;
  severity: SeverityLevel;
  likelihood: string;
  impact: string;
  priority_rank: number;
  priority_rationale: string;
  what_is_wrong: string;
  why_it_matters: string;
  related_requirement: string;
  supporting_evidence_ids: string[];
  suggested_correction: string;
  how_to_verify: string;
  status: "open" | "in_progress" | "resolved";
  created_at: string;
}

export interface RunComparisonResponse {
  project_id: string;
  baseline_run: VerificationRunRecord;
  current_run: VerificationRunRecord;
  deltas: {
    passed_delta: number;
    failed_delta: number;
    skipped_delta: number;
    coverage_delta_pct: number;
    duration_delta_ms: number;
    fixed_checks: number;
    regressed_checks: number;
  };
  check_diffs: Array<{
    category: string;
    check_name: string;
    baseline_status: string;
    current_status: string;
    outcome: string;
    baseline_actual?: string | null;
    current_actual?: string | null;
    evidence_id?: string | null;
  }>;
}

export interface ReportRecord {
  id: string;
  project_id: string;
  run_id: string;
  user_id: string;
  title: string;
  format: "json" | "markdown" | "html";
  content: string;
  summary: Record<string, unknown>;
  created_at: string;
}

export interface AssistantContextAnalysis {
  project_id: string;
  domain_key: string;
  domain_label: string;
  intended_users: string;
  tech_stack: string[];
  identified_risks: string[];
  recommended_plan: Array<{ engine: EngineCategory; why_relevant: string }>;
  missing_requirements_and_gaps: string[];
  untested_areas: string[];
  top_priorities: Array<{
    rank: number;
    title: string;
    severity: string;
    why_it_matters: string;
    evidence_id?: string | null;
  }>;
  run_comparison_summary?: string | null;
  verification_truth_note: string;
}

export interface AssistantMessageRecord {
  id: string;
  project_id: string;
  user_id: string;
  role: "user" | "assistant";
  content: string;
  mode: string;
  analysis_snapshot: Record<string, unknown>;
  created_at: string;
}
