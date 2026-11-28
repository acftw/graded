"""Checking a grade.toml against the rubric, and comparing it with the answer key."""

from __future__ import annotations

import tempfile
import textwrap
import tomllib
from pathlib import Path

from graded import runner
from graded.tasks import Task

RESPONSES = ("A", "B")
PREFERRED = ("A", "B", "tie")
STRENGTHS = ("slightly", "clearly", "much")
SEVERITIES = ("critical", "major", "minor")
CATEGORIES = ("correctness", "instructions", "efficiency", "security", "explanation", "code_quality")
DIMENSIONS = ("instructions", "correctness", "efficiency", "code_quality", "explanation")
NEEDS_EVIDENCE = ("correctness", "security")
MIN_JUSTIFICATION_WORDS = 60
MIN_SUMMARY_WORDS = 6
SEVERITY_WEIGHT = {"critical": 3, "major": 2, "minor": 1}


def run_user_tests(task: Task) -> dict[str, list[runner.Result]]:
    """Run your tests on both responses: {"A": [...], "B": [...]}."""
    out = {}
    for which in RESPONSES:
        code = runner.extract_code(task.response(which), task.language)
        if task.language == "python":
            out[which] = runner.run_python(code, task.tests)
        else:
            out[which] = runner.run_cpp(code, task.tests)
    return out


def user_test_names(task: Task) -> list[str]:
    if not task.tests.exists():
        return []
    if task.language == "python":
        return runner.python_tests(task.tests)
    return runner.cpp_cases(task.tests)


def check_grade(task: Task) -> tuple[list[str], list[str], dict]:
    """Return (errors, warnings, grade). A grade with errors cannot be revealed."""
    errors: list[str] = []
    warnings: list[str] = []
    if not task.grade_file.exists():
        return [f"{task.grade_file.name} not found. Run `graded start {task.number}` first."], [], {}
    try:
        grade = tomllib.loads(task.grade_file.read_text())
    except tomllib.TOMLDecodeError as exc:
        return [f"grade.toml is not valid TOML: {exc}"], [], {}

    names = user_test_names(task)
    if not names:
        what = "a test_ function in my_tests.py" if task.language == "python" else "a NAME.in / NAME.out pair in cases/"
        errors.append(f"Write at least one test first: {what}.")

    preferred = grade.get("preferred")
    if preferred not in PREFERRED:
        errors.append('preferred must be "A", "B" or "tie".')
    if preferred in RESPONSES and grade.get("strength") not in STRENGTHS:
        errors.append('strength must be "slightly", "clearly" or "much".')

    justification = str(grade.get("justification", "")).strip()
    words = len(justification.split())
    if words < MIN_JUSTIFICATION_WORDS:
        errors.append(f"justification has {words} words; write at least {MIN_JUSTIFICATION_WORDS}.")
    if "TODO" in justification:
        errors.append("justification still contains TODO.")

    scores = grade.get("scores", {})
    for which in RESPONSES:
        s = scores.get(which, {})
        for dim in DIMENSIONS:
            v = s.get(dim)
            if not isinstance(v, int) or not 1 <= v <= 5:
                errors.append(f"scores.{which}.{dim} must be a whole number from 1 to 5 (got {v!r}).")

    issues = grade.get("issues", [])
    if not issues:
        warnings.append("You listed no issues. Real answers almost always have at least a minor one.")
    results = None
    for i, issue in enumerate(issues, 1):
        where = f"issue {i}"
        if issue.get("response") not in RESPONSES:
            errors.append(f'{where}: response must be "A" or "B".')
        if issue.get("severity") not in SEVERITIES:
            errors.append(f"{where}: severity must be one of {', '.join(SEVERITIES)}.")
        if issue.get("category") not in CATEGORIES:
            errors.append(f"{where}: category must be one of {', '.join(CATEGORIES)}.")
        summary = str(issue.get("summary", ""))
        if len(summary.split()) < MIN_SUMMARY_WORDS or "TODO" in summary:
            errors.append(f"{where}: write a summary of at least {MIN_SUMMARY_WORDS} words saying what goes wrong.")
        needs = issue.get("category") in NEEDS_EVIDENCE and issue.get("severity") in ("critical", "major")
        evidence = issue.get("evidence")
        if needs and not evidence:
            errors.append(
                f"{where}: a {issue.get('severity')} {issue.get('category')} issue needs evidence: "
                "the name of one of your tests that shows it."
            )
        if evidence and issue.get("response") in RESPONSES:
            if evidence not in names:
                known = ", ".join(names) or "none"
                errors.append(f"{where}: evidence {evidence!r} is not one of your tests ({known}).")
            else:
                if results is None:
                    results = run_user_tests(task)
                r = next(r for r in results[issue["response"]] if r.name == evidence)
                if r.ok:
                    errors.append(
                        f"{where}: your test {evidence!r} passes on response {issue['response']}, "
                        "so it doesn't show this problem."
                    )

    # Consistency warnings: the verdict should follow from the issues and scores.
    if preferred in RESPONSES and not errors:
        other = "B" if preferred == "A" else "A"
        weight = {w: sum(SEVERITY_WEIGHT[x["severity"]] for x in issues if x.get("response") == w) for w in RESPONSES}
        if weight[preferred] > weight[other]:
            warnings.append(
                f"You prefer {preferred}, but the issues you listed weigh more against {preferred}. "
                "Make sure the justification explains why."
            )
        total = {w: sum(scores[w].values()) for w in RESPONSES}
        if total[preferred] < total[other]:
            warnings.append(f"You prefer {preferred}, but {other} has the higher total score.")
    if preferred == "tie" and issues:
        warnings.append("A tie is rare when the answers have different problems. Check that this is what you mean.")
    return errors, warnings, grade


def _hidden_test_file(checks: list[dict], folder: Path) -> Path:
    path = folder / "hidden_tests.py"
    body = ["import solution", ""]
    for c in checks:
        body.append(f"def test_{c['name']}():")
        body.append(textwrap.indent(c["code"].strip(), "    "))
        body.append("")
    path.write_text("\n".join(body))
    return path


def _hidden_cases(checks: list[dict], folder: Path) -> Path:
    cases = folder / "cases"
    cases.mkdir()
    for c in checks:
        (cases / f"{c['name']}.in").write_text(c["stdin"])
        (cases / f"{c['name']}.out").write_text(c["stdout"])
    return cases


def run_hidden_checks(task: Task, code: str) -> list[runner.Result]:
    """Run the answer key's hidden tests on a piece of code."""
    checks = task.key()["checks"]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        if task.language == "python":
            return runner.run_python(code, _hidden_test_file(checks, tmp))
        return runner.run_cpp(code, _hidden_cases(checks, tmp))


def _matches(mine: dict, theirs: dict) -> bool:
    if mine.get("response") != theirs["response"]:
        return False
    if mine.get("category") == theirs["category"]:
        return True
    output_kinds = {"correctness", "instructions", "security"}
    return mine.get("category") in output_kinds and theirs["category"] in output_kinds


def compare(grade: dict, key: dict) -> dict:
    """How your grade lines up with the key."""
    important = [k for k in key["issues"] if k["severity"] in ("critical", "major")]
    mine = grade.get("issues", [])
    found = [k for k in important if any(_matches(m, k) for m in mine)]
    return {
        "preferred_match": grade.get("preferred") == key["preferred"],
        "your_preferred": grade.get("preferred"),
        "key_preferred": key["preferred"],
        "key_strength": key.get("strength"),
        "important_found": len(found),
        "important_total": len(important),
        "missed": [k["summary"] for k in important if k not in found],
    }
