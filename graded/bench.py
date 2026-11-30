"""The benchmark: coding challenges you design, answered by real AI models, tested by your tests.

Layout of one challenge (bench/challenges/C001-some-name/):

    challenge.toml     title, language, entry (Python), trap (the easy-to-miss requirement)
    prompt.md          the exact text sent to every model
    tests.py | cases/  your tests (Python test_ functions, or C++ NAME.in / NAME.out pairs)
    ideal.md           your reference answer; it must pass every test
    answers/           one file per model answer: MODEL__N.md, verbatim, with a header
    failures.toml      for every failing answer: the prompt line it broke, and what went wrong

Fairness rules, enforced by `graded bench run`:

1. The ideal answer passes every test, so a failing test is not a broken test.
2. Every failing answer has an entry in failures.toml.
3. Every entry quotes the prompt word for word, so a failure can only be for breaking a
   requirement the prompt actually states.

Folders whose names start with "_" are examples and are never counted.
"""

from __future__ import annotations

import json
import math
import re
import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from graded import runner
from graded.tasks import repo_root

HEADER = re.compile(r"\A---\n(.*?)\n---\n", re.S)


@dataclass
class Answer:
    path: Path

    @property
    def id(self) -> str:
        return self.path.stem

    @property
    def meta(self) -> dict:
        m = HEADER.match(self.path.read_text())
        meta = {}
        if m:
            for line in m.group(1).splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
        return meta

    @property
    def model(self) -> str:
        return self.meta.get("model") or self.id.split("__")[0]

    @property
    def body(self) -> str:
        return HEADER.sub("", self.path.read_text(), count=1)


@dataclass
class Challenge:
    path: Path

    @property
    def id(self) -> str:
        return self.path.name

    @property
    def number(self) -> str:
        return self.id.split("-", 1)[0]

    @property
    def meta(self) -> dict:
        return tomllib.loads((self.path / "challenge.toml").read_text())

    @property
    def language(self) -> str:
        return self.meta["language"]

    @property
    def prompt(self) -> str:
        return (self.path / "prompt.md").read_text()

    @property
    def tests(self) -> Path:
        return self.path / ("tests.py" if self.language == "python" else "cases")

    @property
    def example(self) -> bool:
        return self.id.startswith("_")

    def answers(self) -> list[Answer]:
        folder = self.path / "answers"
        return [Answer(p) for p in sorted(folder.glob("*.md"))] if folder.is_dir() else []

    def failures(self) -> dict[str, dict]:
        f = self.path / "failures.toml"
        if not f.exists():
            return {}
        return {x.get("answer", ""): x for x in tomllib.loads(f.read_text()).get("failure", [])}

    def run(self, code: str) -> list[runner.Result]:
        if self.language == "python":
            return runner.run_python(code, self.tests)
        return runner.run_cpp(code, self.tests)


def bench_root(root: Path | None = None) -> Path:
    return (root or repo_root()) / "bench"


def all_challenges(root: Path | None = None, examples: bool = False) -> list[Challenge]:
    folder = bench_root(root) / "challenges"
    if not folder.is_dir():
        return []
    found = [Challenge(p) for p in sorted(folder.iterdir()) if (p / "challenge.toml").exists()]
    return [c for c in found if examples or not c.example]


def find_challenge(ref: str, root: Path | None = None) -> Challenge:
    ref = ref.strip().lower()
    chs = all_challenges(root, examples=True)
    for c in chs:
        digits = re.sub(r"\D", "", c.number)
        if ref in (c.id.lower(), c.number.lower()) or (ref.isdigit() and digits and int(ref) == int(digits)):
            return c
    matches = [c for c in chs if ref in c.id.lower()]
    if len(matches) == 1:
        return matches[0]
    raise SystemExit(f"No single challenge matches {ref!r}. Run `graded bench list`.")


def normalise(text: str) -> str:
    return " ".join(text.replace("`", "").split()).lower()


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9.]+", "-", text.lower()).strip("-")


def next_answer_path(ch: Challenge, model: str) -> Path:
    folder = ch.path / "answers"
    folder.mkdir(exist_ok=True)
    n = 1
    while (folder / f"{slug(model)}__{n}.md").exists():
        n += 1
    return folder / f"{slug(model)}__{n}.md"


def save_answer(ch: Challenge, model: str, text: str, via: str, settings: str = "default", when: str = "") -> Path:
    path = next_answer_path(ch, model)
    header = (
        f"---\nmodel: {model}\nvia: {via}\ncollected: {when or date.today().isoformat()}\nsettings: {settings}\n---\n"
    )
    path.write_text(header + text.strip() + "\n")
    return path


def evaluate(ch: Challenge) -> dict:
    """Run the ideal answer and every model answer; check the fairness rules."""
    problems: list[str] = []
    meta = ch.meta
    ideal_results = []
    ideal_file = ch.path / "ideal.md"
    try:
        ideal_code = runner.extract_code(ideal_file.read_text(), ch.language) if ideal_file.exists() else ""
    except ValueError:
        ideal_code = ""
    if not ideal_code.strip():
        problems.append("ideal.md has no code: write your reference answer")
    else:
        ideal_results = ch.run(ideal_code)
        for r in ideal_results:
            if not r.ok:
                problems.append(f"your ideal answer fails {r.name} ({r.status}): fix the test or the answer")
    if not ideal_results and ideal_code.strip():
        problems.append("no tests found")

    prompt = normalise(ch.prompt)
    failures = ch.failures()
    answers = []
    for a in ch.answers():
        try:
            code = runner.extract_code(a.body, ch.language)
        except ValueError:
            code = ""
        if code.strip():
            results = ch.run(code)
            failed = [r.name for r in results if not r.ok]
            detail = {r.name: f"{r.status}: {r.detail}".strip(": ") for r in results if not r.ok}
        else:
            failed, detail = ["no code block"], {"no code block": f"no ```{ch.language} block in the answer"}
        row = {
            "id": a.id,
            "model": a.model,
            "via": a.meta.get("via", ""),
            "collected": a.meta.get("collected", ""),
            "settings": a.meta.get("settings", ""),
            "passed": not failed,
            "failed": failed,
            "detail": detail,
        }
        note = failures.get(a.id)
        if not failed and note:
            problems.append(f"{a.id} passes every test but has an entry in failures.toml")
        if failed:
            if note is None:
                problems.append(f"{a.id} fails {', '.join(failed)} but has no entry in failures.toml")
            else:
                quote = str(note.get("requirement", ""))
                if not quote.strip():
                    problems.append(f"failures.toml / {a.id}: quote the prompt line it broke in `requirement`")
                elif normalise(quote) not in prompt:
                    problems.append(f"failures.toml / {a.id}: the requirement quote is not in prompt.md word for word")
                if len(str(note.get("what", "")).split()) < 8:
                    problems.append(f"failures.toml / {a.id}: explain what went wrong in `what` (8+ words)")
                row["requirement"] = quote
                row["what"] = str(note.get("what", "")).strip()
        answers.append(row)
    for name in failures:
        if name not in {a["id"] for a in answers}:
            problems.append(f"failures.toml mentions {name}, but there is no answers/{name}.md")
    return {
        "id": ch.id,
        "title": meta.get("title", ch.id),
        "language": ch.language,
        "trap": meta.get("trap", ""),
        "author": meta.get("author", ""),
        "tests": len(ideal_results),
        "ideal_ok": bool(ideal_results) and all(r.ok for r in ideal_results),
        "answers": answers,
        "problems": problems,
    }


def wilson(passes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a pass rate."""
    if n == 0:
        return 0.0, 1.0
    p = passes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def summarise(challenges: list[dict]) -> dict:
    """Per-model pass rates over every valid challenge."""
    valid = [c for c in challenges if c["ideal_ok"] and not c["problems"]]
    models: dict[str, dict] = {}
    for c in valid:
        for a in c["answers"]:
            m = models.setdefault(a["model"], {"model": a["model"], "answers": 0, "passed": 0, "broken_by": set()})
            m["answers"] += 1
            m["passed"] += a["passed"]
            if not a["passed"]:
                m["broken_by"].add(c["id"])
    rows = []
    for m in models.values():
        lo, hi = wilson(m["passed"], m["answers"])
        rows.append(
            {
                "model": m["model"],
                "answers": m["answers"],
                "passed": m["passed"],
                "pass_rate": m["passed"] / m["answers"],
                "ci95": [round(lo, 3), round(hi, 3)],
                "challenges_failed": len(m["broken_by"]),
            }
        )
    rows.sort(key=lambda r: (r["pass_rate"], r["model"]))
    total = sum(r["answers"] for r in rows)
    passed = sum(r["passed"] for r in rows)
    beaten = [c for c in valid if any(not a["passed"] for a in c["answers"])]
    return {
        "challenges": len(valid),
        "challenges_with_answers": sum(1 for c in valid if c["answers"]),
        "challenges_that_broke_a_model": len(beaten),
        "models": rows,
        "answers": total,
        "fail_rate": (total - passed) / total if total else None,
    }


def run_all(root: Path | None = None) -> dict:
    challenges = [evaluate(c) for c in all_challenges(root)]
    return {"challenges": challenges, "summary": summarise(challenges)}


def save_results(data: dict, root: Path | None = None) -> Path:
    path = bench_root(root) / "results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + "\n")
    return path
