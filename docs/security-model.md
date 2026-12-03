# VERIFLOW Security & Safe Execution Model

## Core Principles
1. **Never execute untrusted user code in the main FastAPI process.**
   - Static analyzers (Code Quality, Security, Efficiency static rules, HTML/JSX Accessibility parser) parse source text via `ast` / regex / token inspection without importing or executing uploaded files.
   - Test execution (Engine 4) runs inside a **fresh isolated subprocess** in a temporary directory with:
     - Stripped environment variables (no Firebase credentials, no `GEMINI_API_KEY`, no `LOCAL_JWT_SECRET`).
     - Strict wall-clock timeout (`SUBPROCESS_TIMEOUT_SECONDS`, default 20s).
     - `PYTHONDONTWRITEBYTECODE=1`, `PYTHONNOUSERSITE=1`.
     - Explicit project scoping and non-root/sandboxed working directory.
2. **Safe File Upload & ZIP Extraction**
   - File size capped (`MAX_UPLOAD_SIZE_MB`, default 5 MB).
   - File count capped (`MAX_ZIP_FILES`, default 250 files) and uncompressed ZIP size capped (`MAX_ZIP_UNCOMPRESSED_MB`, default 15 MB) to block ZIP bombs.
   - Strict path traversal protection (`os.path.realpath` prefix verification rejecting `..`, absolute paths, symlinks).
   - Allowed source/config/test extension allowlist (rejects executables `.exe`, `.dll`, `.so`, `.bat`, `.sh` binaries).
3. **Secret Redaction**
   - Detected secret literals are **never stored or returned verbatim** in findings, evidence records, logs, or assistant prompts—they are masked (e.g., `sk_live_****9a2f`).
4. **Authorization & Ownership**
   - Every project, requirement, run, evidence record, recommendation, report, and assistant conversation verifies `record.user_id == authenticated_user.uid`.
5. **External URL Scope Authorization**
   - Active browser/axe-core checks against an external target URL require explicit user confirmation (`authorized_target_confirmed=true`) and reject loopback/private SSRF targets unless explicitly enabled for local verification.
