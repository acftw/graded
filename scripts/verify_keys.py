"""Check every answer key against the responses it describes.

SPOILERS: this prints the hidden test names. It is for maintaining the tasks, not for
practising; run it only after you have graded everything (or when adding a task).

For each task, every hidden test must fail on exactly the responses listed in its
`fails_on`, and pass on the others. Exit code 1 if anything is off.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from graded import grading, runner  # noqa: E402
from graded.tasks import all_tasks  # noqa: E402


def verify(quiet: bool = False) -> list[str]:
    problems = []
    for task in all_tasks():
        key = task.key()
        if key is None:
            continue
        expected = {c["name"]: set(c["fails_on"]) for c in key["checks"]}
        failed = {name: set() for name in expected}
        for which in grading.RESPONSES:
            code = runner.extract_code(task.response(which), task.language)
            for r in grading.run_hidden_checks(task, code):
                if not r.ok:
                    failed[r.name.removeprefix("test_")].add(which)
        bad = [n for n in expected if expected[n] != failed[n]]
        for n in bad:
            problems.append(f"{task.id}/{n}: expected to fail on {sorted(expected[n])}, failed on {sorted(failed[n])}")
        if not quiet:
            print(f"{'ok ' if not bad else 'BAD'} {task.id}: {len(expected)} hidden tests")
    return problems


if __name__ == "__main__":
    problems = verify()
    for p in problems:
        print("  " + p)
    sys.exit(1 if problems else 0)
