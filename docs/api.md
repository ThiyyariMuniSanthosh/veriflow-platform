# VERIFLOW REST API Documentation

Base URL: `/api`  
Authentication: `Authorization: Bearer <token>` (Firebase ID Token when Firebase is configured, or Local Verified JWT in local mode).

## System
- `GET /api/health` — Returns service status, active persistence mode (`firebase_firestore` or `local_verified_sqlite`), assistant mode (`gemini_ai_assisted` or `local_context_rules_engine`), and `challenge_vertical`.

## Authentication
- `POST /api/auth/register` — `{ email, password, display_name }` → `201` `{ access_token, token_type, user }` (Local Verified Mode).
- `POST /api/auth/login` — `{ email, password }` → `200` `{ access_token, token_type, user }`.
- `GET /api/auth/me` — Returns verified `UserProfile`.
- `PATCH /api/auth/me` — `{ display_name?, organization? }` → Updated `UserProfile`.

## Projects & Requirements
- `GET /api/projects` — List projects owned by authenticated user.
- `POST /api/projects` — `{ name, description, intended_users, tech_stack, target_url?, authorized_target_confirmed? }` → `201` `ProjectRecord`.
- `GET /api/projects/{project_id}` — Fetch owned project (`403` on cross-user access).
- `PATCH /api/projects/{project_id}` — Update metadata and recompute domain classification.
- `DELETE /api/projects/{project_id}` — Delete project and cascade child records & files (`204`).
- `GET /api/projects/{project_id}/files` — List staged source files in workspace.
- `POST /api/projects/{project_id}/upload` — `multipart/form-data` source/ZIP upload with size, extension, ZIP-bomb, and path-traversal guards.
- `POST /api/projects/{project_id}/load-sample/{variant}` — Stage built-in sample (`flawed` or `fixed`).
- `GET /api/projects/{project_id}/requirements` — List tracked requirements.
- `POST /api/projects/{project_id}/requirements` — Add functional/non-functional requirement.
- `PATCH /api/projects/{project_id}/requirements/{req_id}` — Update requirement.
- `DELETE /api/projects/{project_id}/requirements/{req_id}` — Delete requirement.

## Verification Engines & Proof Engine
- `POST /api/projects/{project_id}/verify?sync=false` — Launch verification run across selected engines (`code_quality`, `security`, `efficiency`, `testing`, `accessibility`, `alignment`).
- `GET /api/projects/{project_id}/runs` — List verification runs.
- `GET /api/projects/{project_id}/runs/{run_id}` — Get run status & summary counts.
- `GET /api/projects/{project_id}/runs/{run_id}/results` — Per-engine summary & measured metrics.
- `GET /api/projects/{project_id}/runs/{run_id}/evidence?category=&status=` — Proof Engine evidence records.
- `GET /api/projects/{project_id}/compare?baseline_run_id=&current_run_id=` — Structured before/after run comparison and check diffs.
- `GET /api/recommendations` / `GET /api/projects/{project_id}/recommendations` — Explainable prioritized recommendations.
- `PATCH /api/recommendations/{rec_id}/status?new_status=open|in_progress|resolved` — Update remediation status.

## Intelligent Assistant & Reports
- `GET /api/projects/{project_id}/assistant/context` — Project classification, risk assessment, recommended engine plan, and gaps.
- `GET /api/projects/{project_id}/assistant/messages` — Conversation history.
- `POST /api/projects/{project_id}/assistant/messages` — `{ message, run_id? }` → `[user_message, assistant_reply]`.
- `GET /api/projects/{project_id}/reports` — List saved reports.
- `POST /api/projects/{project_id}/reports` — `{ run_id?, title?, format: "json"|"markdown"|"html" }` → `201` `ReportRecord`.
- `GET /api/projects/{project_id}/reports/{report_id}` — Fetch single report.
- `DELETE /api/projects/{project_id}/reports/{report_id}` — Delete report.
