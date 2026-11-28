"""Run code from an AI response against tests, one test per process, with timeouts.

Python tasks: the response's first ```python block is saved as solution.py, and each
`test_*` function in the test file runs in its own process, so one hanging test
cannot block the rest.

C++ tasks: the response's first ```cpp block is compiled, and every NAME.in file in
the cases folder is fed to it on standard input. Output must equal NAME.out exactly,
apart from trailing newlines (trailing spaces count).
"""

from __future__ import annotations

import ast
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

TIMEOUT = float(os.environ.get("GRADED_TIMEOUT", "5"))

FENCES = {
    "python": ("python", "py", "python3"),
    "cpp": ("cpp", "c++", "cc", "cxx"),
}

_PY_HARNESS = """\
import sys, traceback
sys.path.insert(0, ".")
name = sys.argv[1]
try:
    import {module}
    getattr({module}, name)()
except AssertionError as exc:
    print("FAIL", exc if str(exc) else "assertion failed")
    sys.exit(1)
except BaseException as exc:
    print("ERROR", type(exc).__name__ + ": " + str(exc))
    sys.exit(2)
"""


@dataclass
class Result:
    name: str
    status: str  # pass, fail, error, timeout, compile-error
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "pass"


def extract_code(markdown: str, language: str) -> str:
    """Return the first fenced code block written in `language`."""
    for match in re.finditer(r"```([^\n`]*)\n(.*?)```", markdown, re.S):
        tag = match.group(1).strip().lower()
        if tag in FENCES[language]:
            return match.group(2)
    raise ValueError(f"no ```{language} code block found")


def python_tests(test_file: Path) -> list[str]:
    tree = ast.parse(test_file.read_text())
    names = [node.name for node in tree.body if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")]
    return list(dict.fromkeys(names))  # a redefined test runs once, as its last definition


def run_python(code: str, test_file: Path, names: list[str] | None = None) -> list[Result]:
    names = names if names is not None else python_tests(test_file)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "solution.py").write_text(code)
        module = "graded_tests_" + test_file.stem
        shutil.copy(test_file, tmp / f"{module}.py")
        (tmp / "harness.py").write_text(_PY_HARNESS.format(module=module))
        return [_run_one_python(tmp, name) for name in names]


def _run_one_python(tmp: Path, name: str) -> Result:
    try:
        proc = subprocess.run(
            [sys.executable, "harness.py", name],
            cwd=tmp,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return Result(name, "timeout", f"still running after {TIMEOUT:g} s")
    last = (proc.stdout.strip().splitlines() or [""])[-1]
    if proc.returncode == 0:
        return Result(name, "pass")
    if proc.returncode == 1:
        return Result(name, "fail", last.removeprefix("FAIL ").strip())
    return Result(name, "error", last.removeprefix("ERROR ").strip() or proc.stderr.strip()[-300:])


def compile_cpp(code: str, workdir: Path) -> tuple[Path | None, str]:
    src, exe = workdir / "solution.cpp", workdir / "solution"
    src.write_text(code)
    cxx = os.environ.get("CXX", "c++")
    proc = subprocess.run(
        [cxx, "-std=c++17", "-O2", "-o", str(exe), str(src)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None, proc.stderr.strip()
    return exe, ""


def run_cpp_input(exe: Path, stdin: str) -> tuple[str, str]:
    """Return (status, stdout) for one run. status is ok, timeout or error."""
    try:
        proc = subprocess.run([str(exe)], input=stdin, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return "timeout", ""
    if proc.returncode != 0:
        return "error", f"exit code {proc.returncode}"
    return "ok", proc.stdout


def same_output(actual: str, expected: str) -> bool:
    return actual.rstrip("\n") == expected.rstrip("\n")


def cpp_cases(cases_dir: Path) -> list[str]:
    return sorted(p.stem for p in cases_dir.glob("*.in")) if cases_dir.is_dir() else []


def run_cpp(code: str, cases_dir: Path, names: list[str] | None = None) -> list[Result]:
    names = names if names is not None else cpp_cases(cases_dir)
    with tempfile.TemporaryDirectory() as tmp:
        exe, err = compile_cpp(code, Path(tmp))
        if exe is None:
            first = err.splitlines()[0] if err else "compiler error"
            return [Result(name, "compile-error", first) for name in names]
        results = []
        for name in names:
            stdin = (cases_dir / f"{name}.in").read_text()
            expected_file = cases_dir / f"{name}.out"
            if not expected_file.exists():
                results.append(Result(name, "error", f"missing {name}.out"))
                continue
            status, out = run_cpp_input(exe, stdin)
            if status == "timeout":
                results.append(Result(name, "timeout", f"still running after {TIMEOUT:g} s"))
            elif status == "error":
                results.append(Result(name, "error", out))
            elif same_output(out, expected_file.read_text()):
                results.append(Result(name, "pass"))
            else:
                results.append(Result(name, "fail", f"printed {out.rstrip(chr(10))!r}"))
        return results
