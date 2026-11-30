"""Tests for the benchmark, answer collection and the website."""

from __future__ import annotations

import io
import json
import shutil
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from graded import bench
from graded.cli import main

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "bench" / "challenges" / "_example-sum-numbers"
CORRECT = "```python\ndef sum_numbers(v):\n    return sum(x for x in v if type(x) in (int, float))\n```\n"
WRONG = "```python\ndef sum_numbers(v):\n    return sum(x for x in v if isinstance(x, (int, float)))\n```\n"
QUOTE = "Booleans are not numbers and must be ignored."


@pytest.fixture()
def project(tmp_path, monkeypatch):
    dest = tmp_path / "graded"
    for name in ("tasks", "key"):
        shutil.copytree(ROOT / name, dest / name)
    (dest / "results").mkdir()
    challenge = dest / "bench" / "challenges" / "C001-sum"
    shutil.copytree(EXAMPLE, challenge)
    shutil.rmtree(challenge / "answers")
    (challenge / "answers").mkdir()
    (challenge / "failures.toml").write_text("")
    monkeypatch.setenv("GRADED_ROOT", str(dest))
    return dest


def _challenge(project) -> bench.Challenge:
    return bench.find_challenge("1", project)


def _answer(ch, model, code):
    return bench.save_answer(ch, model, f"Here you go.\n\n{code}", via="test")


def test_example_challenge_is_valid_and_excluded():
    ch = bench.Challenge(EXAMPLE)
    r = bench.evaluate(ch)
    assert r["ideal_ok"] and r["problems"] == []
    assert [a["passed"] for a in r["answers"]] == [False]
    assert ch.example and ch not in bench.all_challenges(ROOT)


def test_passing_answers_need_no_explanation(project):
    ch = _challenge(project)
    _answer(ch, "model-a", CORRECT)
    r = bench.evaluate(ch)
    assert r["problems"] == [] and r["answers"][0]["passed"]


def test_unexplained_failure_is_a_problem(project):
    ch = _challenge(project)
    path = _answer(ch, "model-a", WRONG)
    r = bench.evaluate(ch)
    assert any("no entry in failures.toml" in p for p in r["problems"])
    assert r["answers"][0]["failed"] == ["test_booleans_ignored"]
    assert path.name == "model-a__1.md"


def test_failure_quote_must_appear_in_prompt(project):
    ch = _challenge(project)
    _answer(ch, "model-a", WRONG)
    (ch.path / "failures.toml").write_text(
        '[[failure]]\nanswer = "model-a__1"\nrequirement = "Booleans must count as numbers."\n'
        'what = "isinstance(True, int) is True so booleans are added to the sum."\n'
    )
    assert any("not in prompt.md word for word" in p for p in bench.evaluate(ch)["problems"])
    (ch.path / "failures.toml").write_text(
        f'[[failure]]\nanswer = "model-a__1"\nrequirement = "{QUOTE}"\n'
        'what = "isinstance(True, int) is True so booleans are added to the sum."\n'
    )
    assert bench.evaluate(ch)["problems"] == []


def test_quote_matching_ignores_whitespace_and_backticks(project):
    ch = _challenge(project)
    _answer(ch, "model-a", WRONG)
    (ch.path / "failures.toml").write_text(
        '[[failure]]\nanswer = "model-a__1"\nrequirement = "Only integers and floats count   as numbers."\n'
        'what = "isinstance(True, int) is True so booleans are added to the sum."\n'
    )
    assert bench.evaluate(ch)["problems"] == []


def test_broken_ideal_answer_invalidates_the_challenge(project):
    ch = _challenge(project)
    (ch.path / "ideal.md").write_text(WRONG)
    r = bench.evaluate(ch)
    assert not r["ideal_ok"]
    assert any("ideal answer fails test_booleans_ignored" in p for p in r["problems"])
    assert bench.summarise([r])["challenges"] == 0


def test_answer_without_code_counts_as_a_failure(project):
    ch = _challenge(project)
    bench.save_answer(ch, "model-a", "I can't help with that.", via="test")
    r = bench.evaluate(ch)
    assert r["answers"][0]["failed"] == ["no code block"]


def test_summary_rates_and_intervals(project):
    ch = _challenge(project)
    for _ in range(3):
        _answer(ch, "model-a", CORRECT)
    _answer(ch, "model-b", CORRECT)
    _answer(ch, "model-b", WRONG)
    (ch.path / "failures.toml").write_text(
        f'[[failure]]\nanswer = "model-b__2"\nrequirement = "{QUOTE}"\n'
        'what = "isinstance(True, int) is True so booleans are added to the sum."\n'
    )
    s = bench.run_all(project)["summary"]
    rates = {m["model"]: m for m in s["models"]}
    assert rates["model-a"]["pass_rate"] == 1 and rates["model-b"]["pass_rate"] == 0.5
    assert s["answers"] == 5 and s["fail_rate"] == pytest.approx(0.2)
    lo, hi = rates["model-b"]["ci95"]
    assert 0 < lo < 0.5 < hi < 1


def test_wilson_interval_known_values():
    lo, hi = bench.wilson(7, 9)
    assert round(lo, 3) == 0.453 and round(hi, 3) == 0.937
    assert bench.wilson(0, 0) == (0.0, 1.0)


def test_paste_reads_stdin(project, monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO(CORRECT))
    assert main(["bench", "paste", "1", "--model", "GPT-5", "--via", "chatgpt.com"]) == 0
    saved = _challenge(project).answers()[0]
    assert saved.id == "gpt-5__1" and saved.meta["via"] == "chatgpt.com"
    assert saved.model == "GPT-5"


def test_prompt_strips_comments(project, capsys):
    main(["bench", "prompt", "1"])
    out = capsys.readouterr().out
    assert "<!--" not in out and out.startswith("Write a Python function")


class _FakeAPI(BaseHTTPRequestHandler):
    seen: list[dict] = []

    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _FakeAPI.seen.append({"body": body, "auth": self.headers["Authorization"]})
        reply = {"model": body["model"] + "-2026-01-01", "choices": [{"message": {"content": "Sure.\n\n" + CORRECT}}]}
        data = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def test_collect_through_an_openai_compatible_api(project, monkeypatch, capsys):
    server = HTTPServer(("127.0.0.1", 0), _FakeAPI)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("GRADED_API_BASE", f"http://127.0.0.1:{server.server_port}/v1")
    monkeypatch.setenv("GRADED_API_KEY", "test-key")
    _FakeAPI.seen.clear()
    try:
        assert main(["bench", "collect", "1", "--model", "acme/coder", "--samples", "2"]) == 0
    finally:
        server.shutdown()
    answers = _challenge(project).answers()
    assert [a.id for a in answers] == ["acme-coder__1", "acme-coder__2"]
    assert answers[0].meta["via"] == "api (acme/coder-2026-01-01)"
    assert "temperature 0.7" in answers[0].meta["settings"]
    sent = _FakeAPI.seen[0]
    assert sent["auth"] == "Bearer test-key"
    assert sent["body"]["messages"][0]["content"].startswith("Write a Python function")
    assert all(a["passed"] for a in bench.evaluate(_challenge(project))["answers"])


def test_collect_without_key_explains_alternative(project, monkeypatch, capsys):
    monkeypatch.delenv("GRADED_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert main(["bench", "collect", "1", "--model", "x"]) == 1
    assert "graded bench paste" in capsys.readouterr().out


def test_new_challenge_scaffold(project, capsys):
    assert main(["bench", "new", "Rotate a matrix", "--language", "cpp"]) == 0
    ch = bench.find_challenge("2", project)
    assert ch.language == "cpp" and (ch.path / "cases").is_dir()
    r = bench.evaluate(ch)
    assert any("ideal.md has no code" in p for p in r["problems"])


def test_site_builds_with_and_without_data(project):
    from graded.site import build

    page = build(project).read_text()
    assert '"answers":0' in page and "__DATA__" not in page
    ch = _challenge(project)
    _answer(ch, "model-a", CORRECT)
    _answer(ch, "model-b", WRONG)
    (ch.path / "failures.toml").write_text(
        f'[[failure]]\nanswer = "model-b__1"\nrequirement = "{QUOTE}"\n'
        'what = "booleans pass the isinstance(x, int) check and get added to the sum."\n'
    )
    page = build(project).read_text()
    data = json.loads(page.split("const DATA = ", 1)[1].split(";\n", 1)[0])
    assert data["summary"]["challenges"] == 1 and len(data["summary"]["models"]) == 2
    assert data["challenges"][0]["example"]["requirement"] == QUOTE


def test_site_escapes_script_breakouts(project):
    from graded.site import build

    ch = _challenge(project)
    (ch.path / "challenge.toml").write_text(
        (ch.path / "challenge.toml").read_text().replace('trap = "', 'trap = "</script><script>alert(1)</script> ')
    )
    page = build(project).read_text()
    assert "</script><script>alert(1)" not in page
