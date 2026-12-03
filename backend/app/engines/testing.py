"""Engine 4: Testing — test discovery, isolated subprocess execution, and real coverage reporting."""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List

from app.config import get_settings
from app.engines.base import CheckEvidence, EngineRunOutput, Timer, aggregate_status, collect_source_files
from app.models.domain import EngineCategory, SeverityLevel, VerificationStatus

TEST_FILE_PATTERN = re.compile(r"^(test_.*\.py|.*_test\.py|.*\.(test|spec)\.(js|jsx|ts|tsx))$", re.IGNORECASE)


def _isolated_env() -> Dict[str, str]:
    """Build a strictly stripped environment without API keys, Firebase, or JWT secrets."""
    safe_env: Dict[str, str] = {
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "0",
        "PATH": os.environ.get("PATH", ""),
    }
    if "SYSTEMROOT" in os.environ:
        safe_env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    if "TEMP" in os.environ:
        safe_env["TEMP"] = os.environ["TEMP"]
    if "TMP" in os.environ:
        safe_env["TMP"] = os.environ["TMP"]
    return safe_env


def run_testing_engine(workspace: Path) -> EngineRunOutput:
    timer = Timer()
    category = EngineCategory.TESTING.value
    files = collect_source_files(workspace)
    checks: List[CheckEvidence] = []

    if not files:
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Test Discovery",
                expected_result="Workspace contains source and test files",
                actual_result="No files uploaded in project workspace",
                status=VerificationStatus.SKIPPED,
                severity=SeverityLevel.INFO,
                reproduction_guidance="Upload project files first.",
                recommended_remediation="Upload test files alongside application source code.",
                duration_ms=timer.elapsed_ms(),
            )
        )
        return EngineRunOutput(
            category=category,
            status=VerificationStatus.SKIPPED,
            summary="No files uploaded for test discovery.",
            duration_ms=timer.elapsed_ms(),
            checks=checks,
        )

    discovered = [
        str(f.relative_to(workspace)).replace("\\", "/")
        for f in files
        if TEST_FILE_PATTERN.match(f.name)
    ]
    python_tests = [p for p in discovered if p.endswith(".py")]
    js_tests = [p for p in discovered if not p.endswith(".py")]

    if not discovered:
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Automated Test Discovery",
                expected_result="At least one automated test file (test_*.py, *_test.py, *.test.ts/js)",
                actual_result="Zero automated test files discovered in workspace",
                status=VerificationStatus.FAIL,
                severity=SeverityLevel.HIGH,
                reproduction_guidance="Search workspace for test_*.py, *_test.py, *.test.*, or *.spec.*.",
                recommended_remediation="Add unit and integration tests covering core requirements and edge cases.",
                measurement={"discovered_tests": 0},
                duration_ms=timer.elapsed_ms(),
            )
        )
        return EngineRunOutput(
            category=category,
            status=VerificationStatus.FAIL,
            summary="No automated test files discovered.",
            duration_ms=timer.elapsed_ms(),
            checks=checks,
            metrics={"discovered_files": 0, "coverage_percent": None},
        )

    settings = get_settings()
    coverage_pct = None

    if python_tests:
        if importlib.util.find_spec("pytest") is None:
            checks.append(
                CheckEvidence(
                    category=category,
                    check_name="Pytest Runner Availability",
                    expected_result="pytest installed in isolated runner environment",
                    actual_result=f"Discovered {len(python_tests)} Python test file(s), but pytest is not installed in this environment",
                    status=VerificationStatus.SKIPPED,
                    severity=SeverityLevel.MEDIUM,
                    reproduction_guidance="Install backend dependencies (pip install -r backend/requirements.txt).",
                    recommended_remediation="Ensure pytest is installed in the isolated execution environment.",
                    duration_ms=timer.elapsed_ms(),
                )
            )
        else:
            with tempfile.TemporaryDirectory(prefix="veriflow_test_") as tmp_dir:
                tmp_path = Path(tmp_dir)
                run_dir = tmp_path / "sut"
                shutil.copytree(workspace, run_dir)
                junit_xml = tmp_path / "junit.xml"
                cov_xml = tmp_path / "cov.xml"

                has_cov = importlib.util.find_spec("pytest_cov") is not None
                cmd = [
                    sys.executable,
                    "-m",
                    "pytest",
                    f"--junitxml={junit_xml}",
                    "--tb=short",
                    "-q",
                ]
                if has_cov:
                    cmd.extend(["--cov=.", f"--cov-report=xml:{cov_xml}"])

                try:
                    proc = subprocess.run(
                        cmd,
                        cwd=str(run_dir),
                        env=_isolated_env(),
                        capture_output=True,
                        text=True,
                        timeout=settings.subprocess_timeout_seconds,
                    )
                    if junit_xml.exists():
                        tree = ET.parse(junit_xml)
                        root = tree.getroot()
                        for tc in root.iter("testcase"):
                            classname = tc.attrib.get("classname", "")
                            name = tc.attrib.get("name", "unknown_test")
                            duration_ms = float(tc.attrib.get("time", "0")) * 1000.0
                            failure = tc.find("failure")
                            error = tc.find("error")
                            skipped = tc.find("skipped")

                            if failure is not None:
                                msg = (failure.attrib.get("message") or failure.text or "Assertion failed").strip().splitlines()[0][:240]
                                checks.append(
                                    CheckEvidence(
                                        category=category,
                                        check_name=f"Pytest: {name}",
                                        expected_result=f"Test case {classname}.{name} passes all assertions",
                                        actual_result=f"FAILED: {msg}",
                                        status=VerificationStatus.FAIL,
                                        severity=SeverityLevel.HIGH,
                                        file_path=python_tests[0],
                                        reproduction_guidance=f"Run pytest -k {name} in isolated project directory.",
                                        recommended_remediation="Inspect the failing assertion and fix the defective logic or boundary condition.",
                                        duration_ms=duration_ms,
                                        measurement={"classname": classname, "returncode": proc.returncode},
                                    )
                                )
                            elif error is not None:
                                msg = (error.attrib.get("message") or error.text or "Execution error").strip().splitlines()[0][:240]
                                checks.append(
                                    CheckEvidence(
                                        category=category,
                                        check_name=f"Pytest: {name}",
                                        expected_result=f"Test case {classname}.{name} executes without errors",
                                        actual_result=f"ERROR: {msg}",
                                        status=VerificationStatus.ERROR,
                                        severity=SeverityLevel.HIGH,
                                        file_path=python_tests[0],
                                        reproduction_guidance=f"Run pytest -k {name} to inspect traceback.",
                                        recommended_remediation="Resolve missing test dependency or setup exception.",
                                        duration_ms=duration_ms,
                                    )
                                )
                            elif skipped is not None:
                                checks.append(
                                    CheckEvidence(
                                        category=category,
                                        check_name=f"Pytest: {name}",
                                        expected_result=f"Test case {classname}.{name} executes",
                                        actual_result=f"SKIPPED: {skipped.attrib.get('message', 'Skipped by marker')}",
                                        status=VerificationStatus.SKIPPED,
                                        severity=SeverityLevel.INFO,
                                        file_path=python_tests[0],
                                        reproduction_guidance=f"Run pytest -rs -k {name}.",
                                        recommended_remediation="Ensure skipped tests are re-enabled before release.",
                                        duration_ms=duration_ms,
                                    )
                                )
                            else:
                                checks.append(
                                    CheckEvidence(
                                        category=category,
                                        check_name=f"Pytest: {name}",
                                        expected_result=f"Test case {classname}.{name} passes",
                                        actual_result=f"PASSED in {round(duration_ms, 2)} ms",
                                        status=VerificationStatus.PASS,
                                        severity=SeverityLevel.INFO,
                                        file_path=python_tests[0],
                                        reproduction_guidance=f"Run pytest -k {name}.",
                                        recommended_remediation="No action required.",
                                        duration_ms=duration_ms,
                                    )
                                )
                    else:
                        checks.append(
                            CheckEvidence(
                                category=category,
                                check_name="Isolated Pytest Execution",
                                expected_result="Pytest produces JUnit test report",
                                actual_result=f"Pytest exited with code {proc.returncode}: {(proc.stderr or proc.stdout)[:240]}",
                                status=VerificationStatus.ERROR,
                                severity=SeverityLevel.HIGH,
                                file_path=python_tests[0],
                                reproduction_guidance="Run pytest manually in a clean temporary copy.",
                                recommended_remediation="Check test imports and syntax errors.",
                                duration_ms=timer.elapsed_ms(),
                            )
                        )

                    if has_cov and cov_xml.exists():
                        cov_tree = ET.parse(cov_xml)
                        line_rate = cov_tree.getroot().attrib.get("line-rate")
                        if line_rate is not None:
                            coverage_pct = round(float(line_rate) * 100.0, 1)
                except subprocess.TimeoutExpired:
                    checks.append(
                        CheckEvidence(
                            category=category,
                            check_name="Isolated Pytest Execution Timeout",
                            expected_result=f"Test suite completes within {settings.subprocess_timeout_seconds}s",
                            actual_result=f"Execution timed out after {settings.subprocess_timeout_seconds}s and was terminated",
                            status=VerificationStatus.ERROR,
                            severity=SeverityLevel.HIGH,
                            reproduction_guidance="Inspect tests for infinite loops or blocking network calls.",
                            recommended_remediation="Mock external I/O and optimize long-running test cases.",
                            duration_ms=settings.subprocess_timeout_seconds * 1000.0,
                        )
                    )

    if js_tests:
        checks.append(
            CheckEvidence(
                category=category,
                check_name="JavaScript/TypeScript Test Discovery",
                expected_result="JS/TS test execution requires installed project dependencies",
                actual_result=f"Discovered {len(js_tests)} JS/TS test file(s) ({', '.join(js_tests[:3])}); isolated execution skipped because uploaded snapshots do not include node_modules",
                status=VerificationStatus.SKIPPED,
                severity=SeverityLevel.INFO,
                file_path=js_tests[0],
                reproduction_guidance="Run vitest/jest in the local frontend repository with dependencies installed.",
                recommended_remediation="Execute npm test in CI/sandbox where node_modules are restored.",
                duration_ms=1.0,
            )
        )

    elapsed = timer.elapsed_ms()
    overall = aggregate_status(checks)
    passed_n = sum(1 for c in checks if c.status == VerificationStatus.PASS)
    failed_n = sum(1 for c in checks if c.status == VerificationStatus.FAIL)
    cov_str = f" Coverage: {coverage_pct}%." if coverage_pct is not None else " Coverage tool not reported."
    summary = (
        f"Discovered {len(discovered)} test file(s). "
        f"Executed {len(checks)} test check(s): {passed_n} passed, {failed_n} failed.{cov_str}"
    )
    return EngineRunOutput(
        category=category,
        status=overall,
        summary=summary,
        duration_ms=elapsed,
        checks=checks,
        metrics={
            "discovered_files": len(discovered),
            "python_test_files": len(python_tests),
            "js_test_files": len(js_tests),
            "coverage_percent": coverage_pct,
        },
    )
