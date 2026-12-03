# VERIFLOW

### Don't Just Build Software. Prove It Works.

VERIFLOW is an intelligent software verification and proof platform built with **React + TypeScript + Tailwind CSS**, **FastAPI**, **Firebase Authentication & Cloud Firestore** (with an explicit Local Verified Persistence fallback for zero-config testing), **six real verification engines**, an **explainable Recommendation Engine**, a **context-aware Assistant**, and the signature **Proof Engine**.

---

## Official Challenge Alignment

- **Selected Official Challenge Vertical:** `PENDING_OFFICIAL_CONFIRMATION`  
  *(Per challenge rules, no official vertical is invented or assumed without checking the official vertical list. Update `CHALLENGE_VERTICAL` in `.env`, `docs/challenge-alignment.md`, and this section once confirmed.)*
- **Target Persona:** Full-stack developers and small engineering teams building user-facing web applications (e.g., student examination portals, e-commerce checkouts) without a dedicated QA/AppSec department.
- **Problem Statement:** Developers rely on disconnected linters and generic AI chat tools that issue unverified assurances without proving that code meets functional requirements, security hygiene, efficiency, testing, and accessibility standards.
- **Proposed Solution:** VERIFLOW translates project purpose, target users, and requirements into a context-aware verification plan, runs six real verification engines in safe static/isolated environments, records traceable evidence in the Proof Engine, and prioritizes remediation transparently.
- **Innovation & Differentiation (The Proof Engine):** Every check produces a traceable evidence record (`verification_id`, timestamp, expected vs. actual result, `PASS`/`FAIL`/`SKIPPED`/`ERROR`, execution duration, reproduction steps, remediation, and previous-run diff). VERIFLOW never reports a check as `PASS` unless it was actually executed and passed.

---

## System Architecture

See [docs/architecture.md](docs/architecture.md) and [docs/security-model.md](docs/security-model.md).

```text
veriflow/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint + CORS + security middleware
│   │   ├── config.py                # Env-based settings (Pydantic)
│   │   ├── engines/                 # Six verification engines
│   │   │   ├── code_quality.py      # AST syntax, complexity, duplication, stack detection
│   │   │   ├── security.py          # Redacted secrets, SAST AST, dependency advisories
│   │   │   ├── efficiency.py        # Quadratic loops, async blocking, footprint & timing
│   │   │   ├── testing.py           # Test discovery & isolated pytest subprocess + coverage
│   │   │   ├── accessibility.py     # HTML/ARIA/WCAG contrast + authorized live axe-core
│   │   │   └── alignment.py         # Requirement-to-evidence traceability mapping
│   │   ├── middleware/              # Rate limiting & HTTP security headers
│   │   ├── models/                  # Shared domain enums
│   │   ├── routes/                  # Auth, Projects, Verification, Assistant & Reports
│   │   ├── schemas/                 # Pydantic request/response models
│   │   └── services/                # Firebase/SQLite store, safe uploads, Proof Engine, Assistant
│   ├── tests/                       # Automated pytest API & engine test suite
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── components/              # Design system primitives, AppShell, Recharts visualizations
│       ├── context/                 # AuthContext & WorkspaceContext
│       ├── pages/                   # All 17 connected application pages
│       ├── services/                # Typed REST client & Firebase Web SDK wrapper
│       └── tests/                   # Vitest + Testing Library + axe-core smoke tests
├── samples/
│   ├── student-exam-app-flawed/     # Labelled sample with deliberate harmless issues
│   └── student-exam-app-fixed/      # Corrected version proving run-to-run improvement
├── docs/
│   ├── api.md
│   ├── architecture.md
│   ├── challenge-alignment.md
│   └── security-model.md
├── firestore.rules                  # Strict owner-only Firestore rules for all 9 collections
├── firestore.indexes.json
├── firebase.json
└── .env.example
```

---

## Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Recharts, Lucide React
- **Backend:** Python 3.12, FastAPI, Pydantic, Uvicorn, BeautifulSoup4, PyJWT
- **Database & Auth:** Firebase Authentication + Cloud Firestore (with clearly labelled Local Verified SQLite/JWT mode when Firebase keys are omitted)
- **Verification & Testing:** Pytest, `pytest-cov`, Ruff, ESLint, Vitest, `axe-core`, Playwright (`@playwright/test`, `axe-playwright-python`)

---

## Assistant Decision-Making Logic

1. **Context Classification:** Inspects `project.description`, `intended_users`, and `tech_stack` to classify domain profiles (e.g., `student_examination`, `ecommerce_shopping`, `healthcare_clinical`, `general_software`).
2. **Risk & Check Selection:** Surfaces domain risks (e.g., student PII & grade accuracy for exam portals; payment integrity & authorization for shopping apps) and explains why each engine matters.
3. **Explainable Prioritization:** Ranks failed checks by `(severity, likelihood, linked_requirement_priority)` and exposes the exact rationale—never unexplained magic scores.
4. **Honest AI Mode:** Uses `google-genai` when `GEMINI_API_KEY` is configured (with secrets redacted from prompts), and otherwise runs a clearly labelled **Local Context-Aware Rules Engine**.

---

## Database Structure (Cloud Firestore — 9 Collections)

Enforced by `firestore.rules` and `backend/app/services/firebase_service.py`:
- `users`
- `projects`
- `project_requirements`
- `verification_runs`
- `verification_results`
- `evidence_records`
- `recommendations`
- `reports`
- `assistant_conversations`

---

## Setup & Installation

### 1. Configure Environment
Copy `.env.example` to `.env` (or `backend/.env` and `frontend/.env`).  
Leave Firebase and Gemini variables blank to run immediately in **Local Verified Mode**, or fill in your Firebase project + service account credentials for live Cloud Firestore & Firebase Auth.

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Demo Walkthrough (Flawed → Fixed Verification)

1. Register/sign in at `/auth`.
2. Create a project at `/projects/new` (click **Fill Student Exam Demo Details**).
3. In `/workspace`, click **+ Add Exam Demo Requirements**, then click **Load Sample: Flawed Exam App**.
4. Open `/verify` and click **Run Selected Verification** (`Run #1`). Inspect failures in **Security**, **Testing**, **Accessibility**, **Code Quality**, **Efficiency**, and **Proof Engine**.
5. Return to `/workspace`, click **Load Sample: Fixed Exam App**, and rerun verification (`Run #2`).
6. Open `/proof-engine` to compare `Run #1` vs `Run #2` (fixed checks, 100% requirement coverage) and export a JSON/Markdown/HTML proof report at `/reports`.

---

## Testing Instructions

### Backend Tests
```bash
cd backend
pytest -v
```

### Frontend Lint, Build & Accessibility Tests
```bash
cd frontend
npm run lint
npm run build
npm test
```

---

## API Documentation

See [docs/api.md](docs/api.md) or launch the backend and visit `http://127.0.0.1:8000/docs`.

---

## Security & Privacy Considerations

- Uploaded source code is **never** executed in the main FastAPI API process.
- Test execution runs inside an isolated temporary directory with stripped environment variables (no Firebase/Gemini/JWT secrets) and strict timeouts.
- File uploads enforce extension allowlists, size limits, ZIP file-count & uncompressed size limits, and `realpath` path-traversal rejection.
- Detected secret strings are masked immediately via `redact_secret()` before storage or display.
- Live URL `axe-core` checks require explicit user scope confirmation (`authorized_target_confirmed=true`) and reject loopback/private IP SSRF targets.

---

## Assumptions, Limitations & Future Improvements

- **Static JS/TS vs Live Browser:** Without uploaded `node_modules`, JS/TS test discovery reports `SKIPPED` for runner execution rather than fabricating test passes. Live browser `axe-core` requires Playwright Chromium installed and an authorized public URL.
- **Advisory Database:** Security dependency scanning uses a curated offline OSV/CVE rule table by default for deterministic offline execution; future versions can toggle live OSV API queries.
- **Future Improvements:** Ephemeral Docker/Firecracker runner containers for untrusted multi-language builds, GitHub App PR checks, and PDF report rendering.
