"""Tests for the graded tool itself (not for the tasks' answers)."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from graded import grading, runner  # noqa: E402
from graded.cli import main  # noqa: E402
from graded.tasks import all_tasks, find_task  # noqa: E402

GOOD_GRADE = '''
preferred = "A"
strength = "clearly"
justification = """
{words}
"""

[scores.A]
instructions = 3
correctness = 5
efficiency = 5
code_quality = 4
explanation = 4

[scores.B]
instructions = 2
correctness = 2
efficiency = 5
code_quality = 4
explanation = 2

[[issues]]
response = "B"
severity = "critical"
category = "correctness"
summary = "Touching intervals are not merged because the comparison is strict."
evidence = "{evidence}"
'''

TESTS_001 = """
from solution import merge_intervals


def test_touching():
    assert merge_intervals([[1, 2], [2, 3]]) == [[1, 3]]


def test_empty():
    assert merge_intervals([]) == []
"""


@pytest.fixture()
def project(tmp_path, monkeypatch):
    """A throwaway copy of the project, so tests can write grades and results."""
    dest = tmp_path / "graded"
    # Leave out the user's own work (tests, cases, grades), so these tests behave the
    # same however far the user has got with the tasks.
    work = shutil.ignore_patterns("my_tests.py", "grade.toml", "ideal.md", "cases")
    shutil.copytree(ROOT / "tasks", dest / "tasks", ignore=work)
    shutil.copytree(ROOT / "key", dest / "key")
    (dest / "results").mkdir()
    monkeypatch.setenv("GRADED_ROOT", str(dest))
    return dest


def _grade(task, evidence="test_touching", words=70):
    task.tests.write_text(TESTS_001)
    task.grade_file.write_text(GOOD_GRADE.format(words=" ".join(["word"] * words), evidence=evidence))


def test_every_key_matches_its_responses():
    from verify_keys import verify

    assert verify(quiet=True) == []


def test_every_task_is_complete():
    tasks = all_tasks(ROOT)
    assert len(tasks) >= 8
    for t in tasks:
        assert t.language in ("python", "cpp")
        assert (t.path / "prompt.md").read_text().strip()
        for which in "AB":
            assert runner.extract_code(t.response(which), t.language).strip()
        assert t.key() is not None, f"{t.id} has no key"
        if t.language == "python":
            assert t.meta.get("entry"), f"{t.id} needs an entry"


def test_extract_code_picks_the_first_block_of_the_language():
    md = "intro\n```text\nnot code\n```\n```python\nx = 1\n```\n```python\ny = 2\n```"
    assert runner.extract_code(md, "python") == "x = 1\n"
    with pytest.raises(ValueError):
        runner.extract_code(md, "cpp")


def test_hanging_test_times_out_without_blocking_others(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "TIMEOUT", 1.5)
    tests = tmp_path / "t.py"
    tests.write_text(
        "import solution\n\ndef test_hang():\n    solution.forever()\n\n"
        "def test_fine():\n    assert solution.one() == 1\n\n"
        "def test_wrong():\n    assert solution.one() == 2, 'not two'\n\n"
        "def test_crash():\n    solution.missing()\n"
    )
    code = "def forever():\n    while True:\n        pass\n\ndef one():\n    return 1\n"
    results = {r.name: r for r in runner.run_python(code, tests)}
    assert results["test_hang"].status == "timeout"
    assert results["test_fine"].status == "pass"
    assert results["test_wrong"].status == "fail" and results["test_wrong"].detail == "not two"
    assert results["test_crash"].status == "error" and "AttributeError" in results["test_crash"].detail


def test_memory_hog_is_stopped_without_blocking_others(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "MEMORY_MB", 200)
    monkeypatch.setattr(runner, "TIMEOUT", 4)
    tests = tmp_path / "t.py"
    tests.write_text(
        "import solution\n\ndef test_hog():\n    solution.hog()\n\n"
        "def test_fine():\n    assert solution.one() == 1\n"
    )
    # Writes 20 MB at a time (so the pages are really used), up to 1.2 GB, then
    # waits. If the memory limit didn't work this would end as a timeout, not
    # fill the machine.
    code = (
        "import time\n\ndef hog():\n    chunks = []\n    for _ in range(60):\n"
        "        chunks.append(b'x' * (20 << 20))\n    time.sleep(30)\n\n"
        "def one():\n    return 1\n"
    )
    results = {r.name: r for r in runner.run_python(code, tests)}
    assert results["test_hog"].status == "memory"
    assert "200 MB" in results["test_hog"].detail
    assert results["test_fine"].status == "pass"


def test_large_stdin_reaches_the_program_in_full():
    # Far past the 64 KB pipe buffer, like the 200,000-number C++ cases.
    data = "7 " * 500_000
    cmd = [sys.executable, "-c", "import sys; print(len(sys.stdin.read()))"]
    status, code, out, _ = runner._run_limited(cmd, stdin=data)
    assert (status, code, out.strip()) == ("ok", 0, str(len(data)))


def test_long_failure_output_is_shortened(tmp_path):
    cases = tmp_path / "cases"
    cases.mkdir()
    (cases / "long.in").write_text("\n")
    (cases / "long.out").write_text("short\n")
    code = "#include <iostream>\n#include <string>\nint main(){std::cout<<std::string(100000,'x')<<'\\n';}"
    (result,) = runner.run_cpp(code, cases)
    assert result.status == "fail"
    assert len(result.detail) < runner.DETAIL_LIMIT + 50
    assert "100,0" in result.detail  # says how long the full output was


def test_cpp_cases_compare_output_exactly_except_final_newline(tmp_path):
    cases = tmp_path / "cases"
    cases.mkdir()
    (cases / "echo.in").write_text("hi\n")
    (cases / "echo.out").write_text("hi\n")
    (cases / "space.in").write_text("hi\n")
    (cases / "space.out").write_text("hi \n")
    code = (
        "#include <iostream>\n#include <string>\n"
        "int main(){std::string s;std::getline(std::cin,s);std::cout<<s<<'\\n';}"
    )
    results = {r.name: r.status for r in runner.run_cpp(code, cases)}
    assert results == {"echo": "pass", "space": "fail"}
    assert {r.status for r in runner.run_cpp("this is not C++", cases)} == {"compile-error"}


def test_check_accepts_a_complete_grade(project):
    t = find_task("1")
    _grade(t)
    errors, _, _ = grading.check_grade(t)
    assert errors == []


def test_check_rejects_evidence_that_does_not_show_the_problem(project):
    t = find_task("1")
    _grade(t, evidence="test_empty")
    errors, _, _ = grading.check_grade(t)
    assert any("passes on response B" in e for e in errors)


def test_check_rejects_unknown_evidence_and_short_justification(project):
    t = find_task("1")
    _grade(t, evidence="test_nope", words=10)
    errors, _, _ = grading.check_grade(t)
    assert any("not one of your tests" in e for e in errors)
    assert any("write at least 60" in e for e in errors)


def test_check_warns_when_verdict_contradicts_issues(project):
    t = find_task("1")
    _grade(t)
    t.grade_file.write_text(t.grade_file.read_text().replace('preferred = "A"', 'preferred = "B"'))
    _, warnings, _ = grading.check_grade(t)
    assert any("weigh more against B" in w for w in warnings)


def test_reveal_records_first_result_and_stats_reads_it(project, capsys):
    t = find_task("1")
    _grade(t)
    assert main(["reveal", "1"]) == 0
    out = capsys.readouterr().out
    assert "agree" in out and "found 1 of 3" in out
    assert t.result_file.exists()
    assert main(["stats"]) == 0
    assert "1 of 1 (100%)" in capsys.readouterr().out


def test_reveal_refuses_an_incomplete_grade(project, capsys):
    main(["start", "1"])
    assert main(["reveal", "1"]) == 1
    assert not find_task("1").result_file.exists()


def test_ideal_hides_test_names_until_reveal(project, capsys):
    t = find_task("1")
    main(["start", "1"])
    t.ideal_file.write_text(
        "```python\ndef merge_intervals(iv):\n    out = []\n    for s, e in sorted(iv):\n"
        "        if out and s <= out[-1][1]:\n            out[-1][1] = max(out[-1][1], e)\n"
        "        else:\n            out.append([s, e])\n    return out\n```\n"
    )
    assert main(["ideal", "1"]) == 0
    out = capsys.readouterr().out
    assert "hidden test 1" in out and "touching" not in out


def test_start_creates_cpp_starter_cases(project):
    main(["start", "8"])
    t = find_task("8")
    assert (t.tests / "prompt_example.in").exists()
    results = grading.run_user_tests(t)
    assert [r.status for r in results["A"]] == ["fail"]
    assert [r.status for r in results["B"]] == ["fail"]


def test_new_creates_a_task_without_a_key(project, capsys):
    assert main(["new", "Matrix spiral order"]) == 0
    t = find_task("009")
    assert t.title == "Matrix spiral order" and t.key() is None
