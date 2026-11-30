"""Run code from an AI response against tests, one test per process, with time and
memory limits.

Python tasks: the response's first ```python block is saved as solution.py, and each
`test_*` function in the test file runs in its own process, so one hanging test
cannot block the rest.

Every process is stopped after GRADED_TIMEOUT seconds (default 5) or once it uses
more than GRADED_MEMORY_MB of memory (default 1024). macOS ignores setrlimit memory
caps, so the memory limit is enforced by checking the process every 50 ms and
killing it; without this, an answer that calls list() on an infinite iterator can
fill the machine's RAM before the time limit ends.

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
import time
from dataclasses import dataclass
from pathlib import Path

TIMEOUT = float(os.environ.get("GRADED_TIMEOUT", "5"))
MEMORY_MB = float(os.environ.get("GRADED_MEMORY_MB", "1024"))
_POLL = 0.05  # seconds between memory checks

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
    status: str  # pass, fail, error, timeout, memory, compile-error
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


def _memory_mb(pid: int) -> float | None:
    """Resident memory of a running process in MB, or None if it can't be read."""
    try:  # Linux: cheap, no extra process
        with open(f"/proc/{pid}/statm") as f:
            return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 2**20
    except (OSError, ValueError, IndexError):
        pass
    try:  # macOS and other Unixes
        out = subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True, timeout=2)
        return int(out.stdout.strip()) / 1024
    except (OSError, ValueError, subprocess.SubprocessError):
        return None  # the process just ended, or ps is missing: no memory limit


def _memory_detail() -> str:
    return f"used over {MEMORY_MB:g} MB of memory"


DETAIL_LIMIT = 200  # characters of a failure message to show


def _short(text: str) -> str:
    """Cut a failure message so a huge output can't flood the terminal."""
    if len(text) <= DETAIL_LIMIT:
        return text
    return f"{text[:DETAIL_LIMIT]}... ({len(text):,} characters in all)"


def _run_limited(cmd: list[str], cwd: Path | None = None, stdin: str | None = None) -> tuple[str, int, str, str]:
    """Run `cmd` under the TIMEOUT and MEMORY_MB limits.

    Returns (status, returncode, stdout, stderr); status is "ok", "timeout" or "memory".
    Output is collected while waiting, so a chatty process can't block on a full pipe.
    Input is given as a temporary file, not a pipe: a retried communicate() stops
    writing piped input, so anything past the 64 KB pipe buffer would never arrive.
    """
    deadline = time.monotonic() + TIMEOUT
    with tempfile.TemporaryFile() as stdin_file:
        if stdin is not None:
            stdin_file.write(stdin.encode())
            stdin_file.seek(0)
        with subprocess.Popen(
            cmd,
            cwd=cwd,
            text=True,
            stdin=stdin_file if stdin is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as proc:
            while True:
                try:
                    out, err = proc.communicate(timeout=_POLL)
                    return "ok", proc.returncode, out, err
                except subprocess.TimeoutExpired:
                    pass
                if time.monotonic() >= deadline:
                    status = "timeout"
                else:
                    used = _memory_mb(proc.pid)
                    if used is None or used <= MEMORY_MB:
                        continue
                    status = "memory"
                proc.kill()
                out, err = proc.communicate()
                return status, proc.returncode, out, err


def _run_one_python(tmp: Path, name: str) -> Result:
    status, code, out, err = _run_limited([sys.executable, "harness.py", name], cwd=tmp)
    if status == "timeout":
        return Result(name, "timeout", f"still running after {TIMEOUT:g} s")
    if status == "memory":
        return Result(name, "memory", _memory_detail())
    last = (out.strip().splitlines() or [""])[-1]
    if code == 0:
        return Result(name, "pass")
    if code == 1:
        return Result(name, "fail", _short(last.removeprefix("FAIL ").strip()))
    return Result(name, "error", _short(last.removeprefix("ERROR ").strip() or err.strip()[-300:]))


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
    """Return (status, stdout) for one run. status is ok, timeout, memory or error."""
    status, code, out, _ = _run_limited([str(exe)], stdin=stdin)
    if status != "ok":
        return status, ""
    if code != 0:
        return "error", f"exit code {code}"
    return "ok", out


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
            elif status == "memory":
                results.append(Result(name, "memory", _memory_detail()))
            elif status == "error":
                results.append(Result(name, "error", out))
            elif same_output(out, expected_file.read_text()):
                results.append(Result(name, "pass"))
            else:
                results.append(Result(name, "fail", _short(f"printed {out.rstrip(chr(10))!r}")))
        return results
