"""graded: practise grading AI-written code the way AI-training reviewers do.

graded list                 every task and how far you've got
graded start 1              create your test file and grade.toml for task 1
graded run 1                run your tests on response A and response B
graded check 1              check your grade is complete and your evidence holds
graded reveal 1             compare your grade with the answer key
graded ideal 1              run your own ideal answer against the hidden tests
graded stats                how often you agreed with the key
graded new "Task title"     start a task of your own design
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import textwrap

from graded import bench_cli, grading, runner
from graded.tasks import all_tasks, find_task, repo_root

MARK = {
    "pass": "pass",
    "fail": "FAIL",
    "error": "ERROR",
    "timeout": "TIMEOUT",
    "memory": "MEMORY",
    "compile-error": "NO BUILD",
}

GRADE_TEMPLATE = '''\
# Your grade for task {number}: {title}
# Fill in every field, then run:  graded check {number}

# Which answer is better overall: "A", "B" or "tie".
preferred = ""
# How much better: "slightly", "clearly" or "much".
strength = ""

# At least 60 words. Start with the difference that decides it, back it with
# evidence (one of your tests, or an input and the wrong output), then cover
# the smaller problems on both sides.
justification = """
TODO
"""

# Score each answer from 1 (bad) to 5 (excellent).
[scores.A]
instructions = 0   # followed every requirement in the prompt?
correctness = 0    # right results, including edge cases?
efficiency = 0     # meets the time and memory needs?
code_quality = 0   # readable, idiomatic, no needless complexity?
explanation = 0    # the written explanation is accurate and clear?

[scores.B]
instructions = 0
correctness = 0
efficiency = 0
code_quality = 0
explanation = 0

# One [[issues]] block per problem; copy the block as often as you need.
# severity:  critical = wrong result on normal input, or a security hole
#            major    = breaks a stated requirement or a realistic edge case
#            minor    = style, small inefficiency, unclear or slightly wrong wording
# category:  correctness, instructions, efficiency, security, explanation, code_quality
# evidence:  the name of your test that shows the problem
#            (required for critical and major correctness or security issues)
[[issues]]
response = "A"
severity = ""
category = ""
summary = "TODO"
evidence = ""
'''

PY_TESTS_TEMPLATE = '''\
"""Your tests for task {number}: {title}

`solution` holds the code from the response being tested. Every test_ function
runs on its own against response A and against response B, with a time limit,
so an infinite loop only fails that one test.

Start with the prompt's own example, then the edge cases the prompt mentions,
then the ones it doesn't.
"""

from solution import {entry}  # noqa: F401
'''

IDEAL_TEMPLATE = """\
<!-- Your ideal answer to the prompt, as you'd want an AI model to write it:
     a short explanation and one ```{fence} code block. Then run: graded ideal {number} -->

```{fence}
```
"""


def _print_results(results: dict[str, list[runner.Result]]) -> None:
    names = [r.name for r in results["A"]]
    width = max([len(n) for n in names] + [4])
    print(f"  {'test':<{width}}  {'A':<9} {'B':<9}")
    for i, name in enumerate(names):
        a, b = results["A"][i], results["B"][i]
        print(f"  {name:<{width}}  {MARK[a.status]:<9} {MARK[b.status]:<9}")
    for which in ("A", "B"):
        for r in results[which]:
            if not r.ok and r.detail:
                print(f"    {which} / {r.name}: {r.detail}")


def cmd_list(args) -> int:
    for t in all_tasks():
        print(f"  {t.number}  {t.title:<44} {t.language:<7} {t.meta.get('difficulty', ''):<7} {t.status()}")
    return 0


def cmd_start(args) -> int:
    t = find_task(args.task)
    made = []
    if t.language == "python" and not t.tests.exists():
        t.tests.write_text(PY_TESTS_TEMPLATE.format(number=t.number, title=t.title, entry=t.meta["entry"]))
        made.append(t.tests.name)
    if t.language == "cpp" and not t.tests.exists():
        t.tests.mkdir()
        for name, text in t.meta.get("starter_cases", {}).items():
            (t.tests / f"{name}.in").write_text(text["in"])
            (t.tests / f"{name}.out").write_text(text["out"])
        made.append("cases/")
    if not t.grade_file.exists():
        t.grade_file.write_text(GRADE_TEMPLATE.format(number=t.number, title=t.title))
        made.append(t.grade_file.name)
    if not t.ideal_file.exists():
        fence = "python" if t.language == "python" else "cpp"
        t.ideal_file.write_text(IDEAL_TEMPLATE.format(fence=fence, number=t.number))
        made.append(t.ideal_file.name)
    where = t.path.relative_to(repo_root())
    print(f"Task {t.number}: {t.title}")
    print(f"  created in {where}/: {', '.join(made) if made else 'nothing new (files already exist)'}")
    print("  1. read prompt.md, response_a.md and response_b.md")
    if t.language == "python":
        print(f"  2. write tests in my_tests.py, then: graded run {t.number}")
    else:
        print(f"  2. add NAME.in / NAME.out pairs in cases/, then: graded run {t.number}")
    print(f"  3. fill in grade.toml, then: graded check {t.number}")
    return 0


def cmd_run(args) -> int:
    t = find_task(args.task)
    if not grading.user_test_names(t):
        print("No tests yet. Run `graded start` and write some first.")
        return 1
    print(f"Task {t.number}: {t.title}")
    _print_results(grading.run_user_tests(t))
    return 0


def cmd_check(args) -> int:
    t = find_task(args.task)
    errors, warnings, _ = grading.check_grade(t)
    for e in errors:
        print(f"  ✗ {e}")
    for w in warnings:
        print(f"  ! {w}")
    if errors:
        print(f"\n{len(errors)} thing(s) to fix before you can reveal the key.")
        return 1
    print(f"  ✓ Grade complete. When you're happy with it: graded reveal {t.number}")
    return 0


def cmd_reveal(args) -> int:
    t = find_task(args.task)
    key = t.key()
    if key is None:
        print("This task has no answer key (it's one you made yourself).")
        return 1
    errors, _, grade = grading.check_grade(t)
    if errors:
        print("Finish your grade first; `graded check` lists what's missing.")
        return 1
    result = grading.compare(grade, key)
    first_time = not t.result_file.exists()
    if first_time or args.again:
        t.result_file.parent.mkdir(exist_ok=True)
        t.result_file.write_text(json.dumps(result, indent=2) + "\n")

    print(f"Task {t.number}: {t.title}\n")
    verdict = "agree" if result["preferred_match"] else "DISAGREE"
    print(
        f"Preferred answer:   you {result['your_preferred']}, key {key['preferred']} "
        f"({key.get('strength', '')})  -> {verdict}"
    )
    print(f"Serious issues:     you found {result['important_found']} of {result['important_total']}\n")
    print("Key issues")
    for k in key["issues"]:
        print(f"  [{k['response']}] {k['severity']:<8} {k['category']:<13} {k['summary']}")
        if k.get("example"):
            print(textwrap.indent(textwrap.fill(f"e.g. {k['example']}", 88), "      "))
    print("\nYour issues")
    for m in grade.get("issues", []):
        print(f"  [{m.get('response')}] {m.get('severity', ''):<8} {m.get('category', ''):<13} {m.get('summary', '')}")
    print("\nWhy the key decides this way")
    print(textwrap.indent(textwrap.fill(key["notes"], 88), "  "))
    if result["missed"]:
        print("\nProbably missed (check whether one of your issues already covers it):")
        for s in result["missed"]:
            print(f"  - {s}")
    if not first_time and not args.again:
        print("\n(Your first reveal is the one counted in `graded stats`.)")
    return 0


def cmd_ideal(args) -> int:
    t = find_task(args.task)
    if not t.ideal_file.exists():
        print("Run `graded start` first, then write your answer in ideal.md.")
        return 1
    try:
        code = runner.extract_code(t.ideal_file.read_text(), t.language)
    except ValueError as exc:
        print(f"ideal.md: {exc}")
        return 1
    if not code.strip():
        print("ideal.md has an empty code block. Write your answer first.")
        return 1
    revealed = t.result_file.exists()
    total = 0
    passed = 0
    if grading.user_test_names(t):
        if t.language == "python":
            mine = runner.run_python(code, t.tests)
        else:
            mine = runner.run_cpp(code, t.tests)
        print("Your tests")
        for r in mine:
            print(f"  {MARK[r.status]:<9} {r.name}  {r.detail}")
        total, passed = len(mine), sum(r.ok for r in mine)
    if t.key() is not None:
        hidden = grading.run_hidden_checks(t, code)
        print("Hidden tests" + ("" if revealed else " (names shown after you reveal the key)"))
        for i, r in enumerate(hidden, 1):
            name = r.name if revealed else f"hidden test {i}"
            print(f"  {MARK[r.status]:<9} {name}  {r.detail if revealed else ''}")
        total += len(hidden)
        passed += sum(r.ok for r in hidden)
    print(f"\n{passed} of {total} passed.")
    return 0 if passed == total else 1


def cmd_stats(args) -> int:
    rows = []
    for t in all_tasks():
        if t.result_file.exists():
            rows.append((t, json.loads(t.result_file.read_text())))
    if not rows:
        print("Nothing revealed yet. Grade a task and run `graded reveal`.")
        return 0
    agree = sum(r["preferred_match"] for _, r in rows)
    found = sum(r["important_found"] for _, r in rows)
    total = sum(r["important_total"] for _, r in rows)
    for t, r in rows:
        mark = "agree" if r["preferred_match"] else "DISAGREE"
        print(f"  {t.number}  {t.title:<44} {mark:<9} found {r['important_found']}/{r['important_total']}")
    print(f"\nPreferred the same answer as the key: {agree} of {len(rows)} ({100 * agree / len(rows):.0f}%)")
    if total:
        print(f"Serious issues found:                 {found} of {total} ({100 * found / total:.0f}%)")
    return 0


def cmd_new(args) -> int:
    root = repo_root()
    numbers = [int(t.number) for t in all_tasks(root)]
    number = f"{max(numbers, default=0) + 1:03d}"
    slug = re.sub(r"[^a-z0-9]+", "-", args.title.lower()).strip("-")[:40]
    folder = root / "tasks" / f"{number}-{slug}"
    folder.mkdir()
    fence = "python" if args.language == "python" else "cpp"
    entry = '\nentry = "solve"  # the function or class your tests import' if args.language == "python" else ""
    (folder / "task.toml").write_text(
        f'title = "{args.title}"\nlanguage = "{args.language}"\ndifficulty = "medium"\nauthor = "me"{entry}\n'
    )
    (folder / "prompt.md").write_text(
        "<!-- The coding request you'd give an AI model. Be precise: state the inputs, outputs, edge cases\n"
        "     and limits, because a grader can only hold an answer to what the prompt actually says. -->\n"
    )
    for which in ("a", "b"):
        (folder / f"response_{which}.md").write_text(
            f"<!-- Paste a model's answer here (explanation plus one ```{fence} block). -->\n"
        )
    print(f"Created {folder.relative_to(root)}/. Write the prompt, collect two model answers, then grade it.")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="graded", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="list tasks")
    for name, helptext in [
        ("start", "create your test file and grade.toml"),
        ("run", "run your tests on both answers"),
        ("check", "check your grade"),
        ("ideal", "run your ideal answer against all tests"),
    ]:
        sub.add_parser(name, help=helptext).add_argument("task")
    r = sub.add_parser("reveal", help="compare your grade with the key")
    r.add_argument("task")
    r.add_argument("--again", action="store_true", help="count this reveal in stats instead of the first one")
    sub.add_parser("stats", help="your agreement with the keys")
    n = sub.add_parser("new", help="start a task of your own")
    n.add_argument("title")
    n.add_argument("--language", choices=("python", "cpp"), default="python")
    bench_cli.add_parser(sub)
    sub.add_parser("site", help="build the results website into site/")
    args = p.parse_args(argv)
    if args.cmd == "bench":
        return bench_cli.dispatch(args)
    if args.cmd == "site":
        from graded.site import build

        path = build()
        print(f"Wrote {path}")
        return 0
    return {
        "list": cmd_list,
        "start": cmd_start,
        "run": cmd_run,
        "check": cmd_check,
        "reveal": cmd_reveal,
        "ideal": cmd_ideal,
        "stats": cmd_stats,
        "new": cmd_new,
    }[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
