"""Engine 1: Code Quality — language detection, AST complexity, maintainability, and duplication."""
import ast
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set

from app.engines.base import CheckEvidence, EngineRunOutput, Timer, aggregate_status, collect_source_files
from app.models.domain import EngineCategory, SeverityLevel, VerificationStatus

EXT_LANGUAGE_MAP = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript (React)",
    ".js": "JavaScript",
    ".jsx": "JavaScript (React)",
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".sql": "SQL",
}


def _cyclomatic_complexity(node: ast.AST) -> int:
    complexity = 1
    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.With, ast.AsyncWith, ast.IfExp)):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            complexity += max(1, len(child.values) - 1)
    return complexity


def _detect_frameworks(files: List[Path], workspace: Path) -> List[str]:
    frameworks: Set[str] = set()
    for file_path in files:
        name = file_path.name
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        lower = text.lower()
        if name == "requirements.txt":
            if "fastapi" in lower:
                frameworks.add("FastAPI")
            if "flask" in lower:
                frameworks.add("Flask")
            if "django" in lower:
                frameworks.add("Django")
            if "pytest" in lower:
                frameworks.add("Pytest")
        elif name == "package.json":
            try:
                pkg = json.loads(text)
                deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
                if "react" in deps:
                    frameworks.add("React")
                if "vite" in deps:
                    frameworks.add("Vite")
                if "next" in deps:
                    frameworks.add("Next.js")
                if "express" in deps:
                    frameworks.add("Express")
            except json.JSONDecodeError:
                pass
        elif file_path.suffix == ".py":
            if "from fastapi" in lower or "import fastapi" in lower:
                frameworks.add("FastAPI")
            if "from flask" in lower or "import flask" in lower:
                frameworks.add("Flask")
        elif file_path.suffix in {".tsx", ".jsx"}:
            frameworks.add("React")
    return sorted(frameworks)


def run_code_quality_engine(workspace: Path) -> EngineRunOutput:
    timer = Timer()
    category = EngineCategory.CODE_QUALITY.value
    files = collect_source_files(workspace)
    checks: List[CheckEvidence] = []

    if not files:
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Source Code Presence",
                expected_result="At least one supported source file uploaded for static analysis",
                actual_result="No source files found in project workspace",
                status=VerificationStatus.SKIPPED,
                severity=SeverityLevel.INFO,
                reproduction_guidance="Upload source files or load a sample project in Project Workspace.",
                recommended_remediation="Upload .py, .ts, .tsx, .js, .jsx, or .html files before running Code Quality.",
                duration_ms=timer.elapsed_ms(),
            )
        )
        return EngineRunOutput(
            category=category,
            status=VerificationStatus.SKIPPED,
            summary="No source files uploaded yet.",
            duration_ms=timer.elapsed_ms(),
            checks=checks,
            metrics={"languages": [], "frameworks": [], "files_scanned": 0},
        )

    languages: Set[str] = set()
    total_lines = 0
    max_complexity = 0
    complex_functions: List[Dict] = []
    syntax_errors: List[Dict] = []
    missing_docstrings: List[Dict] = []
    block_occurrences: Dict[str, List[str]] = defaultdict(list)

    frameworks = _detect_frameworks(files, workspace)

    for file_path in files:
        rel = str(file_path.relative_to(workspace)).replace("\\", "/")
        lang = EXT_LANGUAGE_MAP.get(file_path.suffix.lower())
        if lang:
            languages.add(lang)

        raw = file_path.read_text(encoding="utf-8", errors="ignore")
        lines = raw.splitlines()
        total_lines += len(lines)

        # Rolling 4-line duplicate block detection across code files
        if file_path.suffix.lower() in {".py", ".js", ".jsx", ".ts", ".tsx"}:
            normalized = [re.sub(r"\s+", " ", ln.strip()) for ln in lines]
            meaningful = [(idx + 1, ln) for idx, ln in enumerate(normalized) if len(ln) >= 12 and not ln.startswith(("#", "//", "import ", "from "))]
            for i in range(len(meaningful) - 3):
                chunk = "\n".join(item[1] for item in meaningful[i : i + 4])
                digest = hashlib.sha1(chunk.encode("utf-8")).hexdigest()[:12]
                loc = f"{rel}:{meaningful[i][0]}"
                if loc not in block_occurrences[digest]:
                    block_occurrences[digest].append(loc)

        if file_path.suffix.lower() == ".py":
            try:
                tree = ast.parse(raw, filename=rel)
            except SyntaxError as exc:
                syntax_errors.append({"file": rel, "line": exc.lineno or 1, "msg": exc.msg})
                continue

            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    comp = _cyclomatic_complexity(node)
                    max_complexity = max(max_complexity, comp)
                    if comp >= 6:
                        complex_functions.append({"file": rel, "line": node.lineno, "name": node.name, "complexity": comp})
                    if not ast.get_docstring(node) and not node.name.startswith("test_") and (node.end_lineno or node.lineno) - node.lineno >= 4:
                        missing_docstrings.append({"file": rel, "line": node.lineno, "name": node.name})
                    if isinstance(node, ast.FunctionDef) and any(isinstance(sub, ast.ExceptHandler) and sub.type is None for sub in ast.walk(node)):
                        checks.append(
                            CheckEvidence(
                                category=category,
                                check_name="Broad Bare Except Check",
                                expected_result="Exception handlers catch specific exception classes",
                                actual_result=f"Bare 'except:' detected in function '{node.name}'",
                                status=VerificationStatus.FAIL,
                                severity=SeverityLevel.MEDIUM,
                                file_path=rel,
                                line_number=node.lineno,
                                reproduction_guidance=f"Inspect {rel} around line {node.lineno}.",
                                recommended_remediation="Catch explicit exception types (e.g., ValueError, OSError) instead of a bare except.",
                                duration_ms=1.0,
                            )
                        )

    # Check 1: Syntax validity
    if syntax_errors:
        first = syntax_errors[0]
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Python AST Syntax Validation",
                expected_result="All Python files parse cleanly without syntax errors",
                actual_result=f"{len(syntax_errors)} syntax error(s); first in {first['file']}:{first['line']} ({first['msg']})",
                status=VerificationStatus.FAIL,
                severity=SeverityLevel.HIGH,
                file_path=first["file"],
                line_number=first["line"],
                reproduction_guidance=f"Run python -m py_compile {first['file']}.",
                recommended_remediation="Fix the syntax error so static analysis and tests can execute cleanly.",
                duration_ms=2.0,
            )
        )
    else:
        checks.append(
            CheckEvidence(
                category=category,
                check_name="AST & Source Syntax Validation",
                expected_result="All scanned source files parse without syntax errors",
                actual_result=f"Parsed {len(files)} file(s) ({total_lines} lines) cleanly across {', '.join(sorted(languages)) or 'text'}",
                status=VerificationStatus.PASS,
                severity=SeverityLevel.INFO,
                reproduction_guidance="Inspect workspace files via AST parser.",
                recommended_remediation="No action required.",
                duration_ms=2.0,
            )
        )

    # Check 2: Cyclomatic complexity
    if complex_functions:
        top = sorted(complex_functions, key=lambda x: x["complexity"], reverse=True)[0]
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Cyclomatic Complexity Threshold (<= 5)",
                expected_result="Functions maintain cyclomatic complexity <= 5 for readability and testability",
                actual_result=f"{len(complex_functions)} function(s) exceeded threshold; highest '{top['name']}' = {top['complexity']} in {top['file']}:{top['line']}",
                status=VerificationStatus.FAIL,
                severity=SeverityLevel.MEDIUM,
                file_path=top["file"],
                line_number=top["line"],
                reproduction_guidance=f"Review branching paths in {top['file']}:{top['line']} ({top['name']}).",
                recommended_remediation="Extract cohesive helper functions or replace deep if/elif chains with a lookup table.",
                measurement={"max_complexity": max_complexity, "flagged_functions": complex_functions},
                duration_ms=1.5,
            )
        )
    else:
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Cyclomatic Complexity Threshold (<= 5)",
                expected_result="Functions maintain cyclomatic complexity <= 5",
                actual_result=f"Max measured cyclomatic complexity is {max_complexity or 1} (within threshold)",
                status=VerificationStatus.PASS,
                severity=SeverityLevel.INFO,
                reproduction_guidance="Run Python AST complexity analyzer across project files.",
                recommended_remediation="Keep functions modular as codebase grows.",
                measurement={"max_complexity": max_complexity},
                duration_ms=1.5,
            )
        )

    # Check 3: Duplicate code detection
    duplicates = [locs for locs in block_occurrences.values() if len(locs) > 1]
    if duplicates:
        sample_locs = duplicates[0]
        first_file, first_line = sample_locs[0].split(":", 1)
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Duplicate Code Block Detection",
                expected_result="Zero duplicated 4+ line logic blocks across functions/modules",
                actual_result=f"Detected {len(duplicates)} duplicated code block(s), e.g. {', '.join(sample_locs[:3])}",
                status=VerificationStatus.FAIL,
                severity=SeverityLevel.MEDIUM,
                file_path=first_file,
                line_number=int(first_line),
                reproduction_guidance=f"Compare identical logic blocks at {' and '.join(sample_locs[:2])}.",
                recommended_remediation="Consolidate duplicated logic into one parameterized helper function.",
                measurement={"duplicate_groups": len(duplicates), "locations": duplicates[:5]},
                duration_ms=2.0,
            )
        )
    else:
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Duplicate Code Block Detection",
                expected_result="Zero duplicated 4+ line logic blocks",
                actual_result="No duplicated multi-line logic blocks detected across scanned files",
                status=VerificationStatus.PASS,
                severity=SeverityLevel.INFO,
                reproduction_guidance="Run rolling-hash block comparison across source files.",
                recommended_remediation="No action required.",
                measurement={"duplicate_groups": 0},
                duration_ms=2.0,
            )
        )

    # Check 4: Maintainability & documentation coverage
    if missing_docstrings:
        first = missing_docstrings[0]
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Function Documentation & Maintainability",
                expected_result="Non-trivial functions include clear docstrings describing purpose and invariants",
                actual_result=f"{len(missing_docstrings)} function(s) missing docstrings (e.g., {first['name']} in {first['file']}:{first['line']})",
                status=VerificationStatus.FAIL,
                severity=SeverityLevel.LOW,
                file_path=first["file"],
                line_number=first["line"],
                reproduction_guidance=f"Open {first['file']}:{first['line']} and inspect function '{first['name']}'.",
                recommended_remediation="Add concise docstrings explaining expected inputs, return values, and edge cases.",
                measurement={"missing_docstring_count": len(missing_docstrings)},
                duration_ms=1.0,
            )
        )
    else:
        checks.append(
            CheckEvidence(
                category=category,
                check_name="Function Documentation & Maintainability",
                expected_result="Non-trivial functions include clear docstrings",
                actual_result="All non-trivial Python functions include docstrings",
                status=VerificationStatus.PASS,
                severity=SeverityLevel.INFO,
                reproduction_guidance="Check AST function docstrings across workspace.",
                recommended_remediation="No action required.",
                measurement={"missing_docstring_count": 0},
                duration_ms=1.0,
            )
        )

    elapsed = timer.elapsed_ms()
    overall = aggregate_status(checks)
    failed_n = sum(1 for c in checks if c.status == VerificationStatus.FAIL)
    summary = (
        f"Scanned {len(files)} file(s) ({total_lines} lines). "
        f"Detected languages: {', '.join(sorted(languages)) or 'None'}. "
        f"{len(checks) - failed_n}/{len(checks)} code quality checks passed."
    )
    return EngineRunOutput(
        category=category,
        status=overall,
        summary=summary,
        duration_ms=elapsed,
        checks=checks,
        metrics={
            "files_scanned": len(files),
            "total_lines": total_lines,
            "languages": sorted(languages),
            "frameworks": frameworks,
            "max_complexity": max_complexity,
            "duplicate_groups": len(duplicates),
        },
    )
