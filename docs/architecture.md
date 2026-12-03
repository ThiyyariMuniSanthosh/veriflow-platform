# VERIFLOW System Architecture

## Overview
VERIFLOW is a full-stack software verification and proof platform with a React + TypeScript + Vite frontend, a FastAPI Python verification backend, Firebase Authentication + Cloud Firestore persistence (with an explicit Local Verified Mode fallback when Firebase credentials are not configured), six real verification engines, an explainable Recommendation Engine, a context-aware Assistant, and the signature Proof Engine.

## High-Level Data Flow
```
[React + Vite UI]
   │  (Bearer Firebase ID Token / Local Verified JWT)
   ▼
[FastAPI REST API + Security Middleware]
   ├── Auth & Ownership Guard (user_id == owner_id)
   ├── Safe Upload Service (extension allowlist, ZIP bomb guard, path traversal guard)
   ├── Verification Orchestrator (BackgroundTasks + isolated subprocess worker)
   │      ├── Engine 1: Code Quality (AST, cyclomatic complexity, duplication, ESLint/Ruff)
   │      ├── Engine 2: Security (secret patterns + redaction, advisory lookup, AST security)
   │      ├── Engine 3: Efficiency (static anti-patterns, bundle/file footprint, timed runs)
   │      ├── Engine 4: Testing (pytest/unittest discovery, isolated execution, coverage)
   │      ├── Engine 5: Accessibility (semantic HTML/ARIA/contrast + axe-core/Playwright)
   │      └── Engine 6: Problem Statement Alignment (requirement-to-evidence mapping)
   ├── Proof Engine (traceable evidence_records, run comparison, report export)
   ├── Recommendation Engine (severity × likelihood × impact × requirement weight)
   └── Context-Aware Assistant (domain/risk/check planner + optional Gemini API)
   ▼
[Cloud Firestore (9 Collections) | Local Isolated SQLite/JSON Persistence]
```

## Firestore Collections
1. `users` — user profiles, preferences, role metadata
2. `projects` — project metadata, stack, intended users, source snapshot info, owner `user_id`
3. `project_requirements` — functional & non-functional requirements with priority & status
4. `verification_runs` — run lifecycle, selected engines, summary metrics, duration
5. `verification_results` — per-engine findings, status, measurements
6. `evidence_records` — Proof Engine immutable-style evidence entries with expected/actual/repro
7. `recommendations` — prioritized, explainable remediation items linked to evidence
8. `reports` — exported JSON/Markdown/HTML verification snapshots
9. `assistant_conversations` — context-aware assistant messages and rationale traces
