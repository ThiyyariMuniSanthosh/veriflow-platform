# VERIFLOW — Challenge Alignment

> **Status:** `PENDING OFFICIAL VERTICAL CONFIRMATION`  
> Per project rules, no official hackathon vertical is invented or assumed without checking the official vertical list provided by the user. Once the official vertical options are supplied, update `SELECTED_VERTICAL` in this file, `README.md`, and `backend/app/config.py`.

## Product Identity
- **Name:** VERIFLOW
- **Tagline:** Don't Just Build Software. Prove It Works.
- **Category:** Developer Tools / Intelligent Software Verification & Quality Proof Platform

## Target User Persona
- **Primary Persona:** **Maya Lin — Full-Stack Developer & Small-Team Tech Lead** building high-trust web applications (ed-tech exam portals, e-commerce checkouts, SaaS dashboards) under tight deadlines without a dedicated QA/AppSec department.
- **Core Problem:** Teams run fragmented linters, ad-hoc test scripts, and generic AI chats that produce unverified claims ("looks good!") without proving whether code actually satisfies functional requirements, security baselines, performance targets, and accessibility standards.
- **Real-World Use Case:** Maya creates a VERIFLOW project for her Student Examination Portal, enters her requirements (role-based auth, input sanitization, WCAG accessibility, score calculation accuracy), uploads her source repository, runs VERIFLOW's six verification engines, inspects traceable Proof Engine evidence records, follows prioritized remediation steps, applies fixes, and compares Run #1 vs Run #2 before exporting an audit-ready verification report.

## How VERIFLOW Satisfies Core Engineering Criteria
1. **Code Quality:** Multi-language static analysis, cyclomatic complexity, maintainability checks, duplicate-block detection, and ESLint/AST diagnostics.
2. **Security:** Secret pattern detection with automatic redaction, dependency advisory scanning, unsafe config/code pattern detection, path-traversal-safe uploads, and isolated subprocess execution (never executing untrusted code in the API process).
3. **Efficiency:** Static performance anti-pattern detection, real measured execution/parse timings, asset/bundle footprint analysis, and before-and-after run delta tracking.
4. **Testing:** Automated test discovery and isolated subprocess execution (`pytest` / `unittest` / JS test runners) reporting `PASS`, `FAIL`, `SKIPPED`, `ERROR`, duration, and actual coverage when available.
5. **Accessibility:** Semantic HTML, label/contrast/keyboard checks, plus `axe-core` integration for rendered UI verification.
6. **Problem Statement Alignment:** Maps extracted functional and non-functional requirements directly to executed verification evidence, explicitly flagging unproven or untested requirements.
