"""Engine 2: Security — secret scanning with redaction, advisory checks, unsafe configs, and static SAST."""
import ast
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

from app.engines.base import CheckEvidence, EngineRunOutput, Timer, aggregate_status, collect_source_files
from app.models.domain import EngineCategory, SeverityLevel, VerificationStatus
from app.services.storage_service import SECRET_PATTERNS, redact_secret

# Curated local vulnerability advisory subset (OSV/CVE references) for offline/deterministic verification
PYTHON_ADVISORIES: Dict[str, Tuple[Tuple[int, ...], str, str]] = {
    "flask": ((2, 2, 5), "CVE-2023-30861", "Session cookie disclosure when Vary: Cookie is omitted; upgrade to >=2.2.5."),
    "pyyaml": ((5, 4, 0), "CVE-2020-14343", "Arbitrary code execution via FullLoader; upgrade to >=5.4 / >=6.0."),
    "requests": ((2, 31, 0), "CVE-2023-32681", "Unintended proxy-authorization header leak on redirects; upgrade to >=2.31.0."),
    "django": ((4, 2, 11), "CVE-2024-27351", "Regular expression DoS in Truncator; upgrade to >=4.2.11."),
    "pillow": ((10, 2, 0), "CVE-2024-28219", "Buffer overflow in image processing; upgrade to >=10.2.0."),
    "cryptography": ((42, 0, 4), "CVE-2024-26130", "NULL pointer dereference with pkcs12; upgrade to >=42.0.4."),
}

NPM_ADVISORIES: Dict[str, Tuple[Tuple[int, ...], str, str]] = {
    "lodash": ((4, 17, 21), "CVE-2021-23337", "Command injection via template; upgrade to >=4.17.21."),
    "axios": ((1, 6, 0), "CVE-2023-45857", "Cross-site request forgery XSRF-TOKEN exposure; upgrade to >=1.6.0."),
    "express": ((4, 19, 2), "CVE-2024-29041", "Open redirect in response.location; upgrade to >=4.19.2."),
}


def _parse_version(ver_str: str) -> Tuple[int, ...]:
    nums = re.findall(r"\d+", ver_str)
    return tuple(int(n) for n in nums[:3]) if nums else (0,)


def _check_dependencies(files: List[Path], workspace: Path, category: str) -> List[CheckEvidence]:
    findings: List[CheckEvidence] = []
    manifest_found = False

    for file_path in files:
        rel = str(file_path.relative_to(workspace)).replace("\\", "/")
        if file_path.name == "requirements.txt":
            manifest_found = True
            for idx, line in enumerate(file_path.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
                clean = line.strip()
                if not clean or clean.startswith("#"):
                    continue
                match = re.match(r"^([A-Za-z0-9_.-]+)==([0-9][A-Za-z0-9_.]*)", clean)
                if not match:
                    continue
                pkg, ver = match.group(1).lower(), match.group(2)
                if pkg in PYTHON_ADVISORIES:
                    min_safe, cve, advice = PYTHON_ADVISORIES[pkg]
                    if _parse_version(ver) < min_safe:
                        findings.append(
                            CheckEvidence(
                                category=category,
                                check_name=f"Dependency Advisory Check ({pkg})",
                                expected_result=f"{pkg} version >= {'.'.join(map(str, min_safe))}",
                                actual_result=f"Pinned vulnerable version {pkg}=={ver} ({cve})",
                                status=VerificationStatus.FAIL,
                                severity=SeverityLevel.HIGH,
                                file_path=rel,
                                line_number=idx,
                                reproduction_guidance=f"Inspect {rel}:{idx} where {pkg}=={ver} is pinned.",
                                recommended_remediation=advice,
                                measurement={"package": pkg, "version": ver, "advisory": cve, "source": "local_osv_advisory_db"},
                                duration_ms=1.0,
                            )
                        )
        elif file_path.name == "package.json":
            manifest_found = True
            try:
                pkg_json = json.loads(file_path.read_text(encoding="utf-8", errors="ignore"))
                deps = {**pkg_json.get("dependencies", {}), **pkg_json.get("devDependencies", {})}
                for dep_name, ver_spec in deps.items():
                    if dep_name.lower() in NPM_ADVISORIES:
                        min_safe, cve, advice = NPM_ADVISORIES[dep_name.lower()]
                        if _parse_version(str(ver_spec)) < min_safe:
                            findings.append(
                                CheckEvidence(
                                    category=category,
                                    check_name=f"NPM Dependency Advisory ({dep_name})",
                                    expected_result=f"{dep_name} >= {'.'.join(map(str, min_safe))}",
                                    actual_result=f"Declared {dep_name}@{ver_spec} matches {cve}",
                                    status=VerificationStatus.FAIL,
                                    severity=SeverityLevel.HIGH,
                                    file_path=rel,
                                    line_number=1,
                                    reproduction_guidance=f"Inspect dependencies in {rel}.",
                                    recommended_remediation=advice,
                                    measurement={"package": dep_name, "version": str(ver_spec), "advisory": cve},
                                    duration_ms=1.0,
                                )
                            )
            except json.JSONDecodeError:
                pass

    if manifest_found and not findings:
        findings.append(
            CheckEvidence(
                category=category,
                check_name="Dependency Vulnerability Advisory Scan",
                expected_result="Zero known vulnerable pinned dependencies in requirements.txt / package.json",
                actual_result="No known vulnerable versions detected against local advisory database",
                status=VerificationStatus.PASS,
                severity=SeverityLevel.INFO,
                reproduction_guidance="Compare pinned versions in manifest files against advisory database.",
                recommended_remediation="Continue monitoring dependencies with pip-audit / npm audit.",
                measurement={"advisory_source": "local_osv_advisory_db"},
                duration_ms=1.0,
            )
        )
    elif not manifest_found:
        findings.append(
            CheckEvidence(
                category=category,
                check_name="Dependency Vulnerability Advisory Scan",
                expected_result="Dependency manifest (requirements.txt or package.json) audited",
                actual_result="No dependency manifest found in uploaded files",
                status=VerificationStatus.SKIPPED,
                severity=SeverityLevel.INFO,
                reproduction_guidance="Include requirements.txt or package.json to enable dependency scanning.",
                recommended_remediation="Pin dependencies in requirements.txt or package.json.",
                duration_ms=0.5,
            )
        )
    return findings


def run_security_engine(workspace: Path) -> EngineRunOutput:
    timer = Timer()
    category = EngineCategory.SECURITY.value
    files = collect_source_files(workspace)
    checks: List[CheckEvidence] = []

    if not files:
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Security Static Analysis",
                expected_result="Source files available for secret and SAST scanning",
                actual_result="No files uploaded in project workspace",
                status=VerificationStatus.SKIPPED,
                severity=SeverityLevel.INFO,
                reproduction_guidance="Upload source files first.",
                recommended_remediation="Upload project source code in Project Workspace.",
                duration_ms=timer.elapsed_ms(),
            )
        )
        return EngineRunOutput(
            category=category,
            status=VerificationStatus.SKIPPED,
            summary="No source files uploaded for security scanning.",
            duration_ms=timer.elapsed_ms(),
            checks=checks,
        )

    secrets_found = 0
    sast_issues = 0

    for file_path in files:
        rel = str(file_path.relative_to(workspace)).replace("\\", "/")
        raw = file_path.read_text(encoding="utf-8", errors="ignore")
        lines = raw.splitlines()

        # 1. Secret scanning with strict redaction
        for line_no, line in enumerate(lines, start=1):
            for label, pattern in SECRET_PATTERNS:
                match = pattern.search(line)
                if match:
                    secrets_found += 1
                    masked = redact_secret(match.group(1))
                    checks.append(
                        CheckEvidence(
                            category=category,
                            check_name=f"Exposed Secret Detection ({label})",
                            expected_result="No hardcoded credentials or API secrets committed in source files",
                            actual_result=f"Potential secret ({masked}) detected in {rel}:{line_no} (value redacted)",
                            status=VerificationStatus.FAIL,
                            severity=SeverityLevel.CRITICAL,
                            file_path=rel,
                            line_number=line_no,
                            reproduction_guidance=f"Inspect {rel} line {line_no} and verify secret origin.",
                            recommended_remediation="Move secret to environment variables (.env) and rotate the exposed credential immediately.",
                            measurement={"redacted_preview": masked},
                            duration_ms=0.8,
                        )
                    )
                    break

            # Unsafe config patterns
            if re.search(r"allow_origins\s*=\s*\[\s*[\"']\*[\"']\s*\]", line) or re.search(r"DEBUG\s*=\s*True\b", line):
                sast_issues += 1
                checks.append(
                    CheckEvidence(
                        category=category,
                        check_name="Unsafe Configuration Pattern",
                        expected_result="No wildcard CORS origins or DEBUG=True in application configuration",
                        actual_result=f"Permissive/debug configuration detected in {rel}:{line_no}",
                        status=VerificationStatus.FAIL,
                        severity=SeverityLevel.MEDIUM,
                        file_path=rel,
                        line_number=line_no,
                        reproduction_guidance=f"Review configuration at {rel}:{line_no}.",
                        recommended_remediation="Restrict CORS origins via environment variables and disable DEBUG mode in production.",
                        duration_ms=0.5,
                    )
                )

            if file_path.suffix.lower() in {".js", ".jsx", ".ts", ".tsx"} and (
                "dangerouslySetInnerHTML" in line or ".innerHTML =" in line or "eval(" in line
            ):
                sast_issues += 1
                checks.append(
                    CheckEvidence(
                        category=category,
                        check_name="Frontend XSS / Unsafe Evaluation Check",
                        expected_result="No unescaped innerHTML, dangerouslySetInnerHTML, or eval() usage",
                        actual_result=f"Unsafe DOM/eval sink found in {rel}:{line_no}",
                        status=VerificationStatus.FAIL,
                        severity=SeverityLevel.HIGH,
                        file_path=rel,
                        line_number=line_no,
                        reproduction_guidance=f"Inspect {rel}:{line_no} for untrusted data flow.",
                        recommended_remediation="Use declarative JSX text binding or sanitize HTML with DOMPurify before rendering.",
                        duration_ms=0.5,
                    )
                )

        # 2. Python AST security checks (never executes user code)
        if file_path.suffix.lower() == ".py":
            try:
                tree = ast.parse(raw, filename=rel)
            except SyntaxError:
                continue

            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    func_name = ""
                    if isinstance(node.func, ast.Name):
                        func_name = node.func.id
                    elif isinstance(node.func, ast.Attribute):
                        base = node.func.value.id if isinstance(node.func.value, ast.Name) else ""
                        func_name = f"{base}.{node.func.attr}" if base else node.func.attr

                    if func_name in {"eval", "exec"}:
                        sast_issues += 1
                        checks.append(
                            CheckEvidence(
                                category=category,
                                check_name=f"Dangerous Code Execution ({func_name})",
                                expected_result="Zero calls to eval() or exec() on dynamic expressions",
                                actual_result=f"Direct call to {func_name}() found in {rel}:{node.lineno}",
                                status=VerificationStatus.FAIL,
                                severity=SeverityLevel.CRITICAL,
                                file_path=rel,
                                line_number=node.lineno,
                                reproduction_guidance=f"Inspect {rel}:{node.lineno} where {func_name}() is invoked.",
                                recommended_remediation="Replace eval()/exec() with ast.literal_eval() or an explicit expression parser.",
                                duration_ms=0.8,
                            )
                        )
                    elif func_name in {"hashlib.md5", "hashlib.sha1"}:
                        sast_issues += 1
                        checks.append(
                            CheckEvidence(
                                category=category,
                                check_name="Weak Cryptographic Hash Algorithm",
                                expected_result="Use SHA-256+ or Argon2/PBKDF2 instead of MD5/SHA1",
                                actual_result=f"Weak hash {func_name}() detected at {rel}:{node.lineno}",
                                status=VerificationStatus.FAIL,
                                severity=SeverityLevel.MEDIUM,
                                file_path=rel,
                                line_number=node.lineno,
                                reproduction_guidance=f"Inspect {rel}:{node.lineno}.",
                                recommended_remediation="Switch to hashlib.sha256() for integrity checks or PBKDF2/bcrypt/Argon2 for credentials.",
                                duration_ms=0.5,
                            )
                        )
                    elif func_name.endswith(".execute") and node.args:
                        arg0 = node.args[0]
                        if isinstance(arg0, ast.JoinedStr) or (
                            isinstance(arg0, ast.BinOp) and isinstance(arg0.op, (ast.Add, ast.Mod))
                        ):
                            sast_issues += 1
                            checks.append(
                                CheckEvidence(
                                    category=category,
                                    check_name="SQL Injection Risk (Dynamic Query String)",
                                    expected_result="Database queries use parameterized placeholders",
                                    actual_result=f"String-interpolated SQL passed to execute() at {rel}:{node.lineno}",
                                    status=VerificationStatus.FAIL,
                                    severity=SeverityLevel.CRITICAL,
                                    file_path=rel,
                                    line_number=node.lineno,
                                    reproduction_guidance=f"Supply SQL metacharacters (e.g., ' OR '1'='1) to query at {rel}:{node.lineno}.",
                                    recommended_remediation="Pass query parameters as a separate tuple: conn.execute('SELECT ... WHERE id = ?', (value,)).",
                                    duration_ms=0.8,
                                )
                            )
                        elif isinstance(arg0, ast.Name):
                            # Check if variable was built using JoinedStr in same file
                            for assign_node in ast.walk(tree):
                                if isinstance(assign_node, ast.Assign):
                                    if any(isinstance(t, ast.Name) and t.id == arg0.id for t in assign_node.targets):
                                        if isinstance(assign_node.value, (ast.JoinedStr, ast.BinOp)):
                                            sast_issues += 1
                                            checks.append(
                                                CheckEvidence(
                                                    category=category,
                                                    check_name="SQL Injection Risk (Interpolated Query Variable)",
                                                    expected_result="Database queries use parameterized placeholders",
                                                    actual_result=f"Interpolated SQL variable '{arg0.id}' executed at {rel}:{node.lineno}",
                                                    status=VerificationStatus.FAIL,
                                                    severity=SeverityLevel.CRITICAL,
                                                    file_path=rel,
                                                    line_number=node.lineno,
                                                    reproduction_guidance=f"Inspect query variable '{arg0.id}' leading to {rel}:{node.lineno}.",
                                                    recommended_remediation="Use parameterized SQL placeholders (?, %s) with bound arguments.",
                                                    duration_ms=0.8,
                                                )
                                            )
                                            break

    if secrets_found == 0:
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Exposed Secret Pattern Scan",
                expected_result="Zero hardcoded API keys, tokens, or passwords in source files",
                actual_result=f"Scanned {len(files)} file(s); zero exposed secrets detected",
                status=VerificationStatus.PASS,
                severity=SeverityLevel.INFO,
                reproduction_guidance="Run regex secret scanner across project source tree.",
                recommended_remediation="Continue keeping secrets in environment variables.",
                duration_ms=1.0,
            )
        )

    if sast_issues == 0:
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Static Application Security Testing (SAST)",
                expected_result="No unsafe eval, SQL interpolation, weak hashing, or XSS sinks",
                actual_result="Zero SAST anti-patterns detected in scanned Python/JS/TS files",
                status=VerificationStatus.PASS,
                severity=SeverityLevel.INFO,
                reproduction_guidance="Run Python AST and frontend sink SAST checks.",
                recommended_remediation="No action required.",
                duration_ms=1.0,
            )
        )

    checks.extend(_check_dependencies(files, workspace, category))

    elapsed = timer.elapsed_ms()
    overall = aggregate_status(checks)
    failed_n = sum(1 for c in checks if c.status == VerificationStatus.FAIL)
    summary = (
        f"Security scan completed across {len(files)} file(s): "
        f"{secrets_found} secret finding(s), {sast_issues} SAST finding(s), "
        f"{failed_n} total failed check(s)."
    )
    return EngineRunOutput(
        category=category,
        status=overall,
        summary=summary,
        duration_ms=elapsed,
        checks=checks,
        metrics={"secrets_found": secrets_found, "sast_issues": sast_issues, "files_scanned": len(files)},
    )
