"""Grep tests over the source tree: banned constructs stay banned (SR-020, SR-040, SR-13x).

Every later work package keeps these green. Each rule has a self-test that proves the pattern
catches a sample, so a rule cannot pass just because its regex is wrong.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "src" / "incident_reporting"
TEMPLATE_SUFFIXES = {".html", ".txt"}

CSRF_EXEMPT = re.compile(r"csrf_exempt")
UNSAFE_OUTPUT = re.compile(r"\|\s*safe\b|\bmark_safe\b|\{%\s*autoescape\s+off")
RAW_SQL = re.compile(r"\.raw\(|\.extra\(|\bRawSQL\b|\bcursor\.execute\b|\bconnection\.cursor\(")
DANGEROUS_PYTHON = re.compile(r"\beval\(|\bexec\(|\bpickle\b|yaml\.load\(|shell\s*=\s*True")
DANGEROUS_JS = re.compile(
    r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|bindPopup\(\s*['\"`]"
)
INLINE_SCRIPT = re.compile(r"<script(?![^>]*\bsrc=)(?![^>]*application/json)", re.IGNORECASE)
INLINE_STYLE = re.compile(r"<style\b|\sstyle\s*=", re.IGNORECASE)
INLINE_HANDLER = re.compile(r"\son[a-z]+\s*=\s*[\"']", re.IGNORECASE)
DEMO_PASSWORD_LINE = re.compile("DEMO_" + r"[A-Z0-9_]*PASSWORD\s*=")


def files(root: Path, suffixes: set[str]) -> Iterator[Path]:
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix in suffixes and "vendor" not in path.parts:
            yield path


def offenders(
    pattern: re.Pattern[str], paths: Iterator[Path], *, skip: tuple[str, ...] = ()
) -> list[str]:
    found = []
    for path in paths:
        relative = path.relative_to(ROOT).as_posix()
        if any(relative.endswith(suffix) for suffix in skip):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if pattern.search(line):
                found.append(f"{relative}:{number}: {line.strip()}")
    return found


def test_the_source_tree_is_where_the_tests_expect_it() -> None:
    assert (SRC / "config" / "env.py").exists()
    assert len(list(files(SRC, {".py"}))) > 30


def test_sr040_no_csrf_exempt_anywhere() -> None:
    assert offenders(CSRF_EXEMPT, files(SRC, {".py", ".html"})) == []


def test_sr131_no_unsafe_output_marking() -> None:
    allowed = ("core/templatetags",)
    paths = (p for p in files(SRC, {".py", ".html"}) if not any(a in p.as_posix() for a in allowed))
    assert offenders(UNSAFE_OUTPUT, paths) == []


def test_sr130_orm_only_no_raw_sql() -> None:
    assert offenders(RAW_SQL, files(SRC, {".py"}), skip=("config/database.py",)) == []


def test_sr134_no_eval_exec_pickle_or_shell() -> None:
    assert offenders(DANGEROUS_PYTHON, files(SRC, {".py"})) == []


def test_sr132_javascript_never_builds_html_from_strings() -> None:
    assert offenders(DANGEROUS_JS, files(SRC, {".js"})) == []


def test_csp_templates_have_no_inline_script_style_or_handlers() -> None:
    paths = list(files(SRC, TEMPLATE_SUFFIXES))
    assert paths, "base_error.html must exist"
    for pattern in (INLINE_SCRIPT, INLINE_STYLE, INLINE_HANDLER):
        assert offenders(pattern, iter(paths)) == []


def test_sr020_no_fixed_demo_password_in_the_repository() -> None:
    tracked = [
        *files(SRC, {".py", ".html"}),
        *files(ROOT / "tests", {".py"}),
        *(ROOT / name for name in ("README.md", "pyproject.toml") if (ROOT / name).exists()),
        *(
            ROOT / name
            for name in ("Dockerfile", "compose.yaml", ".env.example", "Makefile")
            if (ROOT / name).exists()
        ),
    ]
    # This file holds the pattern's own sample, so it is the one file skipped.
    assert offenders(DEMO_PASSWORD_LINE, iter(tracked), skip=("test_source_rules.py",)) == []


@pytest.mark.parametrize(
    ("pattern", "sample"),
    [
        (CSRF_EXEMPT, "@csrf_exempt"),
        (UNSAFE_OUTPUT, "{{ value|safe }}"),
        (UNSAFE_OUTPUT, "mark_safe(text)"),
        (UNSAFE_OUTPUT, "{% autoescape off %}"),
        (RAW_SQL, "Report.objects.raw('x')"),
        (RAW_SQL, "cursor.execute('x')"),
        (DANGEROUS_PYTHON, "eval(text)"),
        (DANGEROUS_PYTHON, "subprocess.run(x, shell=True)"),
        (DANGEROUS_JS, "node.innerHTML = text"),
        (DANGEROUS_JS, "marker.bindPopup('<b>' + name)"),
        (INLINE_SCRIPT, "<script>alert(1)</script>"),
        (INLINE_STYLE, '<p style="color:red">'),
        (INLINE_HANDLER, '<button onclick="go()">'),
        (DEMO_PASSWORD_LINE, "DEMO_ADMIN_PASSWORD=hunter2"),
    ],
)
def test_the_patterns_catch_their_samples(pattern: re.Pattern[str], sample: str) -> None:
    assert pattern.search(sample)


@pytest.mark.parametrize(
    ("pattern", "sample"),
    [
        (INLINE_SCRIPT, '<script src="/static/a.js"></script>'),
        (INLINE_SCRIPT, '<script type="application/json" id="x">{}</script>'),
        (DANGEROUS_JS, "marker.bindPopup(node)"),
        (UNSAFE_OUTPUT, "{{ value|escape }}"),
    ],
)
def test_the_patterns_leave_safe_code_alone(pattern: re.Pattern[str], sample: str) -> None:
    assert not pattern.search(sample)
