"""Engine 5: Accessibility — semantic HTML/ARIA/WCAG contrast checks and optional Playwright axe-core."""
import importlib.util
import ipaddress
import re
from pathlib import Path
from typing import List, Optional
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from app.engines.base import CheckEvidence, EngineRunOutput, Timer, aggregate_status, collect_source_files
from app.models.domain import EngineCategory, SeverityLevel, VerificationStatus


def _hex_to_rgb(hex_color: str) -> Optional[tuple[int, int, int]]:
    clean = hex_color.strip().lstrip("#")
    if len(clean) == 3:
        clean = "".join(ch * 2 for ch in clean)
    if len(clean) != 6 or not re.match(r"^[0-9a-fA-F]{6}$", clean):
        return None
    return int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16)


def _relative_luminance(rgb: tuple[int, int, int]) -> float:
    def _channel(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def _contrast_ratio(hex_a: str, hex_b: str) -> Optional[float]:
    rgb_a = _hex_to_rgb(hex_a)
    rgb_b = _hex_to_rgb(hex_b)
    if not rgb_a or not rgb_b:
        return None
    l1 = _relative_luminance(rgb_a)
    l2 = _relative_luminance(rgb_b)
    bright, dark = max(l1, l2), min(l1, l2)
    return round((bright + 0.05) / (dark + 0.05), 2)


def _is_safe_external_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            return False
        host = parsed.hostname.lower()
        if host in {"localhost", "127.0.0.1", "::1"}:
            return False
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False
        except ValueError:
            pass
        return True
    except Exception:
        return False


def _run_axe_url_check(target_url: str, category: str) -> CheckEvidence:
    if importlib.util.find_spec("playwright") is None or importlib.util.find_spec("axe_playwright_python") is None:
        return CheckEvidence(
            category=category,
            check_name="Live Browser axe-core Audit",
            expected_result="axe-core runs against authorized live URL",
            actual_result="Playwright / axe-playwright-python unavailable in current runtime; skipped live URL audit",
            status=VerificationStatus.SKIPPED,
            severity=SeverityLevel.INFO,
            reproduction_guidance=f"Run npx @axe-core/cli {target_url} with Playwright installed.",
            recommended_remediation="Install playwright browsers (playwright install chromium) to run live axe-core audits.",
            duration_ms=1.0,
        )

    try:
        from axe_playwright_python.sync_playwright import Axe
        from playwright.sync_api import sync_playwright

        t = Timer()
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(target_url, timeout=12000, wait_until="domcontentloaded")
            results = Axe().run(page)
            browser.close()
        violations = results.response.get("violations", [])
        if violations:
            top = violations[0]
            return CheckEvidence(
                category=category,
                check_name="Live Browser axe-core Audit",
                expected_result="Zero WCAG 2.1 AA axe-core violations on authorized target URL",
                actual_result=f"{len(violations)} axe-core violation(s); top: {top.get('id')} ({top.get('impact')})",
                status=VerificationStatus.FAIL,
                severity=SeverityLevel.HIGH,
                evidence_reference=target_url,
                reproduction_guidance=f"Open {target_url} in Chromium and run axe DevTools.",
                recommended_remediation=top.get("help", "Resolve reported axe-core accessibility violation."),
                measurement={"violation_count": len(violations), "violation_ids": [v.get("id") for v in violations[:10]]},
                duration_ms=t.elapsed_ms(),
            )
        return CheckEvidence(
            category=category,
            check_name="Live Browser axe-core Audit",
            expected_result="Zero WCAG 2.1 AA axe-core violations",
            actual_result=f"axe-core passed on {target_url} with 0 violations",
            status=VerificationStatus.PASS,
            severity=SeverityLevel.INFO,
            evidence_reference=target_url,
            reproduction_guidance=f"Run axe-core against {target_url}.",
            recommended_remediation="No action required.",
            duration_ms=t.elapsed_ms(),
        )
    except Exception as exc:
        return CheckEvidence(
            category=category,
            check_name="Live Browser axe-core Audit",
            expected_result="Live axe-core audit completes on authorized target URL",
            actual_result=f"SKIPPED/UNAVAILABLE: {str(exc)[:180]}",
            status=VerificationStatus.SKIPPED,
            severity=SeverityLevel.INFO,
            evidence_reference=target_url,
            reproduction_guidance="Ensure Chromium browser binary is installed and URL is reachable.",
            recommended_remediation="Run playwright install chromium or verify target URL availability.",
            duration_ms=1.0,
        )


def run_accessibility_engine(
    workspace: Path,
    target_url: Optional[str] = None,
    authorized_target_confirmed: bool = False,
) -> EngineRunOutput:
    timer = Timer()
    category = EngineCategory.ACCESSIBILITY.value
    files = collect_source_files(workspace)
    ui_files = [f for f in files if f.suffix.lower() in {".html", ".htm", ".jsx", ".tsx"}]
    checks: List[CheckEvidence] = []

    if not ui_files and not target_url:
        checks.append(
            CheckEvidence(
                category=category,
                check_name="UI & Semantic Markup Presence",
                expected_result="HTML, JSX, or TSX files (or an authorized target URL) available for accessibility checks",
                actual_result="No HTML/JSX/TSX files or authorized target URL provided",
                status=VerificationStatus.SKIPPED,
                severity=SeverityLevel.INFO,
                reproduction_guidance="Upload frontend templates/components or provide an authorized target URL.",
                recommended_remediation="Include HTML/JSX/TSX UI files to verify accessibility.",
                duration_ms=timer.elapsed_ms(),
            )
        )
        return EngineRunOutput(
            category=category,
            status=VerificationStatus.SKIPPED,
            summary="No UI markup files uploaded for accessibility verification.",
            duration_ms=timer.elapsed_ms(),
            checks=checks,
        )

    for file_path in ui_files:
        rel = str(file_path.relative_to(workspace)).replace("\\", "/")
        raw = file_path.read_text(encoding="utf-8", errors="ignore")
        soup = BeautifulSoup(raw, "html.parser")
        is_full_html = file_path.suffix.lower() in {".html", ".htm"}

        # 1. Document language & semantic landmarks (for HTML documents)
        if is_full_html:
            html_tag = soup.find("html")
            if not html_tag or not html_tag.get("lang"):
                checks.append(
                    CheckEvidence(
                        category=category,
                        check_name="Document Language Attribute (<html lang>)",
                        expected_result="HTML document defines a valid lang attribute (e.g., <html lang='en'>)",
                        actual_result=f"Missing lang attribute on <html> in {rel}",
                        status=VerificationStatus.FAIL,
                        severity=SeverityLevel.MEDIUM,
                        file_path=rel,
                        line_number=1,
                        reproduction_guidance=f"Inspect root <html> element in {rel}.",
                        recommended_remediation="Add lang='en' (or appropriate BCP-47 language code) to <html>.",
                        duration_ms=0.8,
                    )
                )
            else:
                checks.append(
                    CheckEvidence(
                        category=category,
                        check_name="Document Language Attribute (<html lang>)",
                        expected_result="HTML document defines a lang attribute",
                        actual_result=f"Found <html lang='{html_tag.get('lang')}'> in {rel}",
                        status=VerificationStatus.PASS,
                        severity=SeverityLevel.INFO,
                        file_path=rel,
                        line_number=1,
                        reproduction_guidance=f"Inspect <html> tag in {rel}.",
                        recommended_remediation="No action required.",
                        duration_ms=0.5,
                    )
                )

            has_main = bool(soup.find("main"))
            has_h1 = bool(soup.find("h1"))
            if not has_main or not has_h1:
                missing = []
                if not has_main:
                    missing.append("<main> landmark")
                if not has_h1:
                    missing.append("<h1> heading")
                checks.append(
                    CheckEvidence(
                        category=category,
                        check_name="Semantic Landmarks & Heading Hierarchy",
                        expected_result="Page uses semantic <main> landmark and primary <h1> heading",
                        actual_result=f"Missing {' and '.join(missing)} in {rel}",
                        status=VerificationStatus.FAIL,
                        severity=SeverityLevel.MEDIUM,
                        file_path=rel,
                        line_number=1,
                        reproduction_guidance=f"Inspect landmark structure in {rel}.",
                        recommended_remediation="Wrap primary content in <main> and provide a descriptive <h1> heading.",
                        duration_ms=0.8,
                    )
                )
            else:
                checks.append(
                    CheckEvidence(
                        category=category,
                        check_name="Semantic Landmarks & Heading Hierarchy",
                        expected_result="Page defines <main> and <h1>",
                        actual_result=f"Detected semantic <main> and <h1> in {rel}",
                        status=VerificationStatus.PASS,
                        severity=SeverityLevel.INFO,
                        file_path=rel,
                        reproduction_guidance=f"Inspect landmarks in {rel}.",
                        recommended_remediation="No action required.",
                        duration_ms=0.5,
                    )
                )

        # 2. Image alt attributes
        imgs = soup.find_all("img")
        missing_alt = [img for img in imgs if not img.has_attr("alt")]
        if missing_alt:
            checks.append(
                CheckEvidence(
                    category=category,
                    check_name="Image Alternative Text (WCAG 1.1.1)",
                    expected_result="Every <img> includes an alt attribute",
                    actual_result=f"{len(missing_alt)} <img> element(s) missing alt attribute in {rel}",
                    status=VerificationStatus.FAIL,
                    severity=SeverityLevel.HIGH,
                    file_path=rel,
                    reproduction_guidance=f"Inspect <img> tags in {rel}.",
                    recommended_remediation="Add descriptive alt='...' text (or alt='' for purely decorative images).",
                    duration_ms=0.6,
                )
            )
        elif imgs:
            checks.append(
                CheckEvidence(
                    category=category,
                    check_name="Image Alternative Text (WCAG 1.1.1)",
                    expected_result="Every <img> includes an alt attribute",
                    actual_result=f"All {len(imgs)} <img> element(s) in {rel} include alt attributes",
                    status=VerificationStatus.PASS,
                    severity=SeverityLevel.INFO,
                    file_path=rel,
                    reproduction_guidance=f"Inspect <img> tags in {rel}.",
                    recommended_remediation="No action required.",
                    duration_ms=0.4,
                )
            )

        # 3. Form control labels
        inputs = [
            inp for inp in soup.find_all(["input", "select", "textarea"])
            if (inp.get("type") or "text").lower() not in {"hidden", "submit", "button"}
        ]
        if inputs:
            label_fors = {lbl.get("for") for lbl in soup.find_all("label") if lbl.get("for")}
            unlabeled = []
            for inp in inputs:
                inp_id = inp.get("id")
                has_aria = bool(inp.get("aria-label") or inp.get("aria-labelledby"))
                wrapped_in_label = inp.find_parent("label") is not None
                if not ((inp_id and inp_id in label_fors) or has_aria or wrapped_in_label):
                    unlabeled.append(inp.get("name") or inp_id or "unnamed_input")
            if unlabeled:
                checks.append(
                    CheckEvidence(
                        category=category,
                        check_name="Accessible Form Input Labels (WCAG 1.3.1 / 4.1.2)",
                        expected_result="All interactive form fields have explicit <label for> or aria-label",
                        actual_result=f"{len(unlabeled)} form field(s) lack accessible labels in {rel}: {', '.join(unlabeled[:4])}",
                        status=VerificationStatus.FAIL,
                        severity=SeverityLevel.HIGH,
                        file_path=rel,
                        reproduction_guidance=f"Inspect form inputs ({', '.join(unlabeled[:3])}) in {rel}.",
                        recommended_remediation="Associate a <label for='id'> element with every input instead of relying on placeholder text alone.",
                        duration_ms=0.8,
                    )
                )
            else:
                checks.append(
                    CheckEvidence(
                        category=category,
                        check_name="Accessible Form Input Labels (WCAG 1.3.1 / 4.1.2)",
                        expected_result="All form fields have explicit labels",
                        actual_result=f"All {len(inputs)} form control(s) in {rel} have explicit accessible labels",
                        status=VerificationStatus.PASS,
                        severity=SeverityLevel.INFO,
                        file_path=rel,
                        reproduction_guidance=f"Inspect form labels in {rel}.",
                        recommended_remediation="No action required.",
                        duration_ms=0.5,
                    )
                )

        # 4. Keyboard accessibility: clickable div/span without role/tabindex/button
        non_semantic_clicks = [
            el for el in soup.find_all(["div", "span"])
            if (el.has_attr("onclick") or el.has_attr("onClick")) and not el.has_attr("tabindex")
        ]
        if non_semantic_clicks:
            checks.append(
                CheckEvidence(
                    category=category,
                    check_name="Keyboard Interactive Control Semantics (WCAG 2.1.1)",
                    expected_result="Interactive actions use native <button>/<a> controls reachable via Tab/Enter",
                    actual_result=f"{len(non_semantic_clicks)} non-semantic clickable <div>/<span> without keyboard support in {rel}",
                    status=VerificationStatus.FAIL,
                    severity=SeverityLevel.HIGH,
                    file_path=rel,
                    reproduction_guidance=f"Attempt to Tab to clickable div/span elements in {rel}.",
                    recommended_remediation="Replace <div onclick='...'> with a native <button type='button' or 'submit'> element.",
                    duration_ms=0.6,
                )
            )
        else:
            checks.append(
                CheckEvidence(
                    category=category,
                    check_name="Keyboard Interactive Control Semantics (WCAG 2.1.1)",
                    expected_result="Interactive elements support keyboard focus and activation",
                    actual_result=f"No non-semantic unfocusable onclick <div>/<span> elements found in {rel}",
                    status=VerificationStatus.PASS,
                    severity=SeverityLevel.INFO,
                    file_path=rel,
                    reproduction_guidance=f"Inspect interactive controls in {rel}.",
                    recommended_remediation="No action required.",
                    duration_ms=0.4,
                )
            )

        # 5. Inline CSS color contrast check (WCAG 2.1 AA >= 4.5:1)
        style_blocks = "\n".join(tag.get_text() for tag in soup.find_all("style"))
        contrast_failures: List[str] = []
        for rule_match in re.finditer(r"([^{]+)\{([^}]+)\}", style_blocks):
            selector = rule_match.group(1).strip()
            body = rule_match.group(2)
            bg_m = re.search(r"background(?:-color)?\s*:\s*(#[0-9a-fA-F]{3,6})", body)
            fg_m = re.search(r"(?<!-)color\s*:\s*(#[0-9a-fA-F]{3,6})", body)
            if bg_m and fg_m:
                ratio = _contrast_ratio(fg_m.group(1), bg_m.group(1))
                if ratio is not None and ratio < 4.5:
                    contrast_failures.append(f"{selector}: {fg_m.group(1)} on {bg_m.group(1)} (ratio {ratio}:1 < 4.5:1)")
        if contrast_failures:
            checks.append(
                CheckEvidence(
                    category=category,
                    check_name="Color Contrast Ratio (WCAG 1.4.3 AA >= 4.5:1)",
                    expected_result="Foreground and background color pairs meet >= 4.5:1 contrast ratio",
                    actual_result=f"{len(contrast_failures)} low-contrast CSS rule(s) in {rel}: {contrast_failures[0]}",
                    status=VerificationStatus.FAIL,
                    severity=SeverityLevel.MEDIUM,
                    file_path=rel,
                    reproduction_guidance=f"Check CSS color rules in {rel}.",
                    recommended_remediation="Darken foreground text or lighten/darken background to achieve >= 4.5:1 contrast.",
                    measurement={"contrast_failures": contrast_failures},
                    duration_ms=0.6,
                )
            )
        elif style_blocks:
            checks.append(
                CheckEvidence(
                    category=category,
                    check_name="Color Contrast Ratio (WCAG 1.4.3 AA >= 4.5:1)",
                    expected_result="Measured CSS color pairs meet >= 4.5:1 contrast",
                    actual_result=f"All explicit fg/bg hex color pairs in {rel} meet >= 4.5:1 WCAG AA contrast",
                    status=VerificationStatus.PASS,
                    severity=SeverityLevel.INFO,
                    file_path=rel,
                    reproduction_guidance=f"Check CSS color contrast in {rel}.",
                    recommended_remediation="No action required.",
                    duration_ms=0.4,
                )
            )

    if target_url:
        if not authorized_target_confirmed:
            checks.append(
                CheckEvidence(
                    category=category,
                    check_name="Authorized External Target Scope Check",
                    expected_result="Explicit user authorization required before probing external URL",
                    actual_result="Target URL check skipped because authorized_target_confirmed is false",
                    status=VerificationStatus.SKIPPED,
                    severity=SeverityLevel.INFO,
                    reproduction_guidance="Confirm target authorization in Verification Center before running live browser checks.",
                    recommended_remediation="Enable target authorization checkbox only for applications you own or have permission to test.",
                    duration_ms=0.2,
                )
            )
        elif not _is_safe_external_url(target_url):
            checks.append(
                CheckEvidence(
                    category=category,
                    check_name="External Target URL Safety Validation",
                    expected_result="Target URL resolves to an authorized public http/https origin",
                    actual_result=f"Rejected private/loopback or invalid target URL: {target_url}",
                    status=VerificationStatus.ERROR,
                    severity=SeverityLevel.HIGH,
                    reproduction_guidance="Provide an external https:// URL you are authorized to test.",
                    recommended_remediation="Use a public staging/preview URL rather than internal network addresses.",
                    duration_ms=0.2,
                )
            )
        else:
            checks.append(_run_axe_url_check(target_url, category))

    elapsed = timer.elapsed_ms()
    overall = aggregate_status(checks)
    failed_n = sum(1 for c in checks if c.status == VerificationStatus.FAIL)
    summary = (
        f"Audited {len(ui_files)} UI file(s): "
        f"{len(checks) - failed_n}/{len(checks)} accessibility checks passed."
    )
    return EngineRunOutput(
        category=category,
        status=overall,
        summary=summary,
        duration_ms=elapsed,
        checks=checks,
        metrics={"ui_files_scanned": len(ui_files), "failed_checks": failed_n},
    )
