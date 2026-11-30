"""`graded bench ...` commands."""

from __future__ import annotations

import re
import sys

from graded import bench, collect
from graded.tasks import repo_root

CHALLENGE_TOML = """\
title = "{title}"
language = "{language}"
author = "{author}"{entry}
# One sentence naming the easy-to-miss requirement. Shown on the website.
trap = "TODO"
"""

PROMPT_TEMPLATE = """\
<!-- Replace this comment with the exact request sent to every model. State inputs, outputs,
     edge cases and limits precisely: a failure only counts if it breaks a sentence written here. -->
"""

PY_TESTS = '''\
"""Tests for this challenge. Every test_ function runs separately on each answer.

`solution` holds the answer's code. Your ideal answer in ideal.md must pass them all.
"""

from solution import {entry}  # noqa: F401
'''

IDEAL = """\
<!-- Your reference answer. It must pass every test: `graded bench run {number}` checks. -->

```{fence}
```
"""

FAILURES = """\
# One [[failure]] block for every answer that fails a test.
#   answer:      the answer's file name without .md, e.g. "openai-gpt-5__2"
#   requirement: the sentence of prompt.md it breaks, copied word for word
#   what:        what the code does wrong, in a sentence or two
#
# [[failure]]
# answer = ""
# requirement = ""
# what = ""
"""


def _status(result: dict) -> str:
    if result["problems"]:
        return f"{len(result['problems'])} to fix"
    return "valid"


def cmd_list(args) -> int:
    chs = bench.all_challenges(examples=True)
    if not chs:
        print('No challenges yet. Create one with: graded bench new "Title"')
        return 0
    for c in chs:
        r = bench.evaluate(c)
        passed = sum(a["passed"] for a in r["answers"])
        label = " (example, not counted)" if c.example else ""
        print(
            f"  {c.number:<9} {r['title'][:42]:<42} {c.language:<7} "
            f"{len(r['answers'])} answers, {passed} passed  [{_status(r)}]{label}"
        )
    return 0


def cmd_new(args) -> int:
    root = repo_root()
    folder = bench.bench_root(root) / "challenges"
    folder.mkdir(parents=True, exist_ok=True)
    numbers = [int(m.group(1)) for p in folder.iterdir() if (m := re.match(r"C(\d+)-", p.name))]
    number = f"C{max(numbers, default=0) + 1:03d}"
    name = re.sub(r"[^a-z0-9]+", "-", args.title.lower()).strip("-")[:40]
    ch = folder / f"{number}-{name}"
    (ch / "answers").mkdir(parents=True)
    entry = '\nentry = "solve"  # the function or class the tests import' if args.language == "python" else ""
    (ch / "challenge.toml").write_text(
        CHALLENGE_TOML.format(title=args.title, language=args.language, author=args.author, entry=entry)
    )
    (ch / "prompt.md").write_text(PROMPT_TEMPLATE)
    if args.language == "python":
        (ch / "tests.py").write_text(PY_TESTS.format(entry="solve"))
    else:
        (ch / "cases").mkdir()
    fence = "python" if args.language == "python" else "cpp"
    (ch / "ideal.md").write_text(IDEAL.format(number=number, fence=fence))
    (ch / "failures.toml").write_text(FAILURES)
    print(f"Created {ch.relative_to(root)}/")
    print("  1. write prompt.md, the tests and ideal.md, and set entry and trap in challenge.toml")
    print(f"  2. check them:        graded bench run {number}")
    print(f"  3. collect answers:   graded bench prompt {number} | pbcopy   (then paste into a chat app)")
    print(f"                        pbpaste | graded bench paste {number} --model NAME --via chatgpt.com")
    print(f"     or through an API: graded bench collect {number} --model openai/gpt-5 --samples 3")
    return 0


def cmd_prompt(args) -> int:
    text = bench.find_challenge(args.challenge).prompt
    sys.stdout.write(re.sub(r"<!--.*?-->\s*", "", text, flags=re.S))
    return 0


def cmd_paste(args) -> int:
    ch = bench.find_challenge(args.challenge)
    text = sys.stdin.read()
    if not text.strip():
        print("Nothing on standard input. Copy the answer, then: pbpaste | graded bench paste ...")
        return 1
    path = bench.save_answer(ch, args.model, text, via=args.via, settings=args.settings, when=args.date)
    print(f"Saved {path.relative_to(repo_root())}")
    return 0


def cmd_collect(args) -> int:
    ch = bench.find_challenge(args.challenge)
    prompt = re.sub(r"<!--.*?-->\s*", "", ch.prompt, flags=re.S).strip()
    if not prompt:
        print("prompt.md is empty.")
        return 1
    for i in range(args.samples):
        try:
            text, reported = collect.ask(prompt, args.model, args.temperature)
        except collect.CollectError as exc:
            print(f"  ✗ {exc}")
            return 1
        path = bench.save_answer(
            ch,
            args.model,
            text,
            via=f"api ({reported})",
            settings=f"temperature {args.temperature:g}, fresh conversation",
        )
        print(f"  saved {path.relative_to(repo_root())}  ({i + 1}/{args.samples})")
    return 0


def _print_result(r: dict) -> None:
    flag = "ok " if not r["problems"] else "FIX"
    print(f"{flag} {r['id']}: {r['title']}")
    print(f"    ideal answer: {'passes all ' + str(r['tests']) + ' tests' if r['ideal_ok'] else 'NOT passing'}")
    for a in r["answers"]:
        if a["passed"]:
            print(f"    pass  {a['id']}")
        else:
            print(f"    FAIL  {a['id']}: {', '.join(a['failed'])}")
    for p in r["problems"]:
        print(f"    ✗ {p}")


def cmd_run(args) -> int:
    if args.challenge:
        r = bench.evaluate(bench.find_challenge(args.challenge))
        _print_result(r)
        return 1 if r["problems"] else 0
    data = bench.run_all()
    for r in data["challenges"]:
        _print_result(r)
    path = bench.save_results(data)
    s = data["summary"]
    print(f"\n{s['challenges']} valid challenges, {s['answers']} answers. Saved {path.relative_to(repo_root())}")
    return 1 if any(r["problems"] for r in data["challenges"]) else 0


def cmd_table(args) -> int:
    data = bench.run_all()
    valid = [c for c in data["challenges"] if c["ideal_ok"] and not c["problems"]]
    models = [m["model"] for m in data["summary"]["models"]]
    if not valid or not models:
        print("No valid challenges with answers yet.")
        return 0
    width = max(len(c["id"]) for c in valid)
    print(" " * (width + 2) + "".join(f"{m[:20]:>22}" for m in models))
    for c in valid:
        cells = []
        for m in models:
            rows = [a for a in c["answers"] if a["model"] == m]
            cells.append(f"{sum(a['passed'] for a in rows)}/{len(rows)} passed" if rows else "-")
        print(f"  {c['id']:<{width}}" + "".join(f"{x:>22}" for x in cells))
    print()
    for m in data["summary"]["models"]:
        lo, hi = m["ci95"]
        print(
            f"  {m['model']:<28} passed {m['passed']}/{m['answers']} ({100 * m['pass_rate']:.0f}%, "
            f"95% CI {100 * lo:.0f}-{100 * hi:.0f}%), failed {m['challenges_failed']} challenge(s)"
        )
    return 0


def add_parser(sub) -> None:
    b = sub.add_parser("bench", help="the model-breaking benchmark")
    bs = b.add_subparsers(dest="bench_cmd", required=True)
    bs.add_parser("list", help="list challenges")
    n = bs.add_parser("new", help="create a challenge")
    n.add_argument("title")
    n.add_argument("--language", choices=("python", "cpp"), default="python")
    n.add_argument("--author", default="Agastya Chavan")
    bs.add_parser("prompt", help="print a challenge's prompt (pipe it to pbcopy)").add_argument("challenge")
    p = bs.add_parser("paste", help="save an answer from standard input")
    p.add_argument("challenge")
    p.add_argument("--model", required=True, help="model name as shown in the app, e.g. gpt-5")
    p.add_argument("--via", required=True, help="where it came from, e.g. chatgpt.com or gemini.google.com")
    p.add_argument("--settings", default="default chat settings, fresh conversation")
    p.add_argument("--date", default="", help="YYYY-MM-DD (default: today)")
    c = bs.add_parser("collect", help="collect answers through an API")
    c.add_argument("challenge")
    c.add_argument("--model", required=True, help="API model id, e.g. openai/gpt-5")
    c.add_argument("--samples", type=int, default=3)
    c.add_argument("--temperature", type=float, default=0.7)
    bs.add_parser("run", help="test every answer and check the fairness rules").add_argument("challenge", nargs="?")
    bs.add_parser("table", help="pass rates by model and challenge")


def dispatch(args) -> int:
    return {
        "list": cmd_list,
        "new": cmd_new,
        "prompt": cmd_prompt,
        "paste": cmd_paste,
        "collect": cmd_collect,
        "run": cmd_run,
        "table": cmd_table,
    }[args.bench_cmd](args)
