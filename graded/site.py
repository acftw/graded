"""Build the results website (site/index.html) from the benchmark and your practice results."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from graded import bench
from graded.tasks import all_tasks, repo_root

REPO_URL = "https://github.com/acftw/graded"


def collect_data(root: Path | None = None) -> dict:
    root = root or repo_root()
    results = bench.run_all(root)
    valid = [c for c in results["challenges"] if c["ideal_ok"] and not c["problems"]]
    challenges = []
    for c in valid:
        models: dict[str, dict] = {}
        for a in c["answers"]:
            m = models.setdefault(a["model"], {"passed": 0, "total": 0, "failed_tests": set()})
            m["total"] += 1
            m["passed"] += a["passed"]
            m["failed_tests"].update(a["failed"])
        failing = [a for a in c["answers"] if not a["passed"]]
        challenges.append(
            {
                "id": c["id"],
                "title": c["title"],
                "language": "Python" if c["language"] == "python" else "C++",
                "trap": c["trap"],
                "tests": c["tests"],
                "cells": {
                    k: {"passed": v["passed"], "total": v["total"], "failed_tests": sorted(v["failed_tests"])}
                    for k, v in models.items()
                },
                "example": (
                    {"model": failing[0]["model"], "requirement": failing[0]["requirement"], "what": failing[0]["what"]}
                    if failing
                    else None
                ),
            }
        )
    practice = []
    for t in all_tasks(root):
        if t.result_file.exists():
            r = json.loads(t.result_file.read_text())
            practice.append(
                {
                    "title": t.title,
                    "agree": r["preferred_match"],
                    "found": r["important_found"],
                    "total": r["important_total"],
                }
            )
    return {
        "summary": results["summary"],
        "challenges": challenges,
        "practice": practice,
        "practice_tasks": len(all_tasks(root)),
        "updated": date.today().isoformat(),
        "repo": REPO_URL,
    }


def build(root: Path | None = None, out: Path | None = None) -> Path:
    root = root or repo_root()
    out = out or root / "site"
    out.mkdir(parents=True, exist_ok=True)
    data = json.dumps(collect_data(root), separators=(",", ":")).replace("</", "<\\/")
    page = out / "index.html"
    page.write_text(PAGE.replace("__DATA__", data))
    return page


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>graded</title>
<meta name="description" content="Coding tasks designed to break AI models, with every failure proved by a test.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@700;800&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root {
  --paper: #fbfbfa; --card: #ffffff; --ink: #14171c; --ink2: #4b525c; --muted: #6b717a;
  --line: #e3e4e1; --accent: #2a6fdb; --accent-soft: #dbe7fb; --code: #f1f2ef;
  --f0: #eef0ec; --f1: #fde3d3; --f2: #f8b48d; --f3: #ec7c45; --f4: #c74b17;
  --on-f3: #1b0d05; --on-f4: #ffffff;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --paper: #0f1115; --card: #161920; --ink: #e8eaee; --ink2: #b4bac4; --muted: #8b929c;
    --line: #2a2e36; --accent: #6ea2f5; --accent-soft: #1d2a40; --code: #1b1f27;
    --f0: #1d2027; --f1: #3a2a22; --f2: #6d3a20; --f3: #b0521f; --f4: #e8783a;
    --on-f3: #ffffff; --on-f4: #1b0d05;
  }
}
:root[data-theme="dark"] {
  --paper: #0f1115; --card: #161920; --ink: #e8eaee; --ink2: #b4bac4; --muted: #8b929c;
  --line: #2a2e36; --accent: #6ea2f5; --accent-soft: #1d2a40; --code: #1b1f27;
  --f0: #1d2027; --f1: #3a2a22; --f2: #6d3a20; --f3: #b0521f; --f4: #e8783a;
  --on-f3: #ffffff; --on-f4: #1b0d05;
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--paper); color: var(--ink);
  font: 16px/1.55 "IBM Plex Sans", system-ui, sans-serif; -webkit-font-smoothing: antialiased; }
a { color: inherit; }
.wrap { max-width: 1080px; margin: 0 auto; padding: 0 24px; }
nav { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 22px 0;
  font: 500 12px/1 "IBM Plex Mono", monospace; letter-spacing: .08em; text-transform: uppercase; color: var(--ink2); }
nav .links { display: flex; gap: 20px; }
nav .links a { text-underline-offset: 3px; }
header { padding: 36px 0 44px; border-bottom: 1px solid var(--line); }
h1 { margin: 0; font: 800 clamp(56px, 12vw, 124px)/.92 Archivo, sans-serif; letter-spacing: -.04em; }
h1 span { color: var(--accent); }
.lede { max-width: 640px; margin: 22px 0 0; font-size: 19px; color: var(--ink2); }
.stats { display: grid; grid-template-columns: repeat(4, 1fr); border-bottom: 1px solid var(--line); }
.stat { padding: 26px 20px 26px 0; }
.stat + .stat { padding-left: 20px; border-left: 1px solid var(--line); }
.stat b { display: block; font: 700 36px/1.1 Archivo, sans-serif; letter-spacing: -.02em; font-variant-numeric: tabular-nums; }
.stat p { margin: 6px 0 0; font-size: 14px; color: var(--ink2); }
section { padding-top: 56px; }
.eyebrow { margin: 0 0 10px; font: 500 12px/1 "IBM Plex Mono", monospace; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
h2 { margin: 0 0 8px; font: 700 28px/1.2 Archivo, sans-serif; letter-spacing: -.01em; }
.sub { margin: 0 0 22px; max-width: 680px; color: var(--ink2); }
.panel { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 20px; }
.empty { padding: 28px; text-align: center; color: var(--ink2); }
.empty code { font: 14px "IBM Plex Mono", monospace; background: var(--code); padding: 2px 6px; border-radius: 4px; }
/* leaderboard */
.bars { display: grid; gap: 14px; }
.bar-row { display: grid; grid-template-columns: minmax(120px, 220px) 1fr 150px; gap: 14px; align-items: center; }
.bar-row .name { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.bar-row .val { font: 14px "IBM Plex Mono", monospace; color: var(--ink2); text-align: right; font-variant-numeric: tabular-nums; }
.track { position: relative; height: 22px; }
.track .axis { position: absolute; inset: 10px 0 auto 0; height: 2px; background: var(--line); }
.track .fill { position: absolute; left: 0; top: 4px; height: 14px; background: var(--accent); border-radius: 0 4px 4px 0; }
.track .ci { position: absolute; top: 10px; height: 2px; background: var(--ink2); }
.track .ci::before, .track .ci::after { content: ""; position: absolute; top: -5px; width: 2px; height: 12px; background: var(--ink2); }
.track .ci::before { left: 0; } .track .ci::after { right: 0; }
.scale { display: grid; grid-template-columns: minmax(120px, 220px) 1fr 150px; gap: 14px; margin-top: 6px;
  font: 12px "IBM Plex Mono", monospace; color: var(--muted); }
.scale .ticks { display: flex; justify-content: space-between; }
.legend { display: flex; flex-wrap: wrap; gap: 18px; margin-top: 16px; font-size: 13px; color: var(--ink2); }
.legend i { display: inline-block; vertical-align: middle; margin-right: 6px; }
/* matrix */
.matrix-wrap { overflow-x: auto; }
table.matrix { border-collapse: separate; border-spacing: 2px; min-width: 100%; }
.matrix th { font: 500 12px/1.3 "IBM Plex Mono", monospace; color: var(--ink2); padding: 6px 8px; text-align: left; vertical-align: bottom; }
.matrix th.model { text-align: center; min-width: 96px; }
.matrix td.ch { padding: 8px 10px 8px 0; font-weight: 500; min-width: 200px; }
.matrix td.ch small { display: block; color: var(--muted); font: 12px "IBM Plex Mono", monospace; }
.matrix td.cell { text-align: center; font: 500 14px "IBM Plex Mono", monospace; border-radius: 4px; padding: 12px 6px; cursor: default; }
.matrix td.na { color: var(--muted); background: transparent; }
.l0 { background: var(--f0); } .l1 { background: var(--f1); } .l2 { background: var(--f2); }
.l3 { background: var(--f3); color: var(--on-f3); } .l4 { background: var(--f4); color: var(--on-f4); }
.ramp { display: inline-flex; gap: 2px; vertical-align: middle; margin: 0 6px; }
.ramp span { width: 22px; height: 12px; border-radius: 2px; }
#tip { position: fixed; z-index: 10; pointer-events: none; max-width: 300px; padding: 10px 12px; border-radius: 8px;
  background: var(--ink); color: var(--paper); font-size: 13px; line-height: 1.45; opacity: 0; transition: opacity .1s; }
#tip b { display: block; margin-bottom: 2px; }
/* cards */
.cards { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 22px; }
.card .meta { font: 500 12px "IBM Plex Mono", monospace; color: var(--muted); letter-spacing: .04em; text-transform: uppercase; }
.card h3 { margin: 8px 0 10px; font: 700 21px/1.25 Archivo, sans-serif; }
.card .trap { margin: 0 0 14px; color: var(--ink2); }
.card blockquote { margin: 0 0 12px; padding: 10px 14px; border-left: 3px solid var(--f3); background: var(--code); border-radius: 0 6px 6px 0; font-size: 15px; }
.card .what { margin: 0 0 14px; font-size: 15px; color: var(--ink2); }
.chips { display: flex; flex-wrap: wrap; gap: 6px; }
.chip { font: 500 12px "IBM Plex Mono", monospace; padding: 4px 8px; border-radius: 999px; border: 1px solid var(--line); color: var(--ink2); }
.chip.bad { border-color: transparent; background: var(--f1); color: var(--ink); }
/* practice */
.practice { display: grid; grid-template-columns: 280px 1fr; gap: 24px; align-items: start; }
.big { font: 800 56px/1 Archivo, sans-serif; letter-spacing: -.03em; }
.plist { margin: 0; padding: 0; list-style: none; }
.plist li { display: flex; justify-content: space-between; gap: 12px; padding: 10px 0; border-top: 1px solid var(--line); font-size: 15px; }
.plist .tag { font: 13px "IBM Plex Mono", monospace; color: var(--ink2); white-space: nowrap; }
/* method */
.rules { display: grid; grid-template-columns: repeat(2, 1fr); gap: 0 32px; margin: 0; padding: 0; list-style: none; counter-reset: r; }
.rules li { padding: 16px 0 16px 40px; border-top: 1px solid var(--line); position: relative; color: var(--ink2); }
.rules li::before { counter-increment: r; content: counter(r); position: absolute; left: 0; top: 14px;
  font: 700 20px Archivo, sans-serif; color: var(--accent); }
.rules strong { color: var(--ink); }
footer { margin-top: 64px; padding: 24px 0 40px; border-top: 1px solid var(--line); font-size: 14px; color: var(--muted);
  display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
details.table-view { margin-top: 14px; font-size: 14px; color: var(--ink2); }
details.table-view table { border-collapse: collapse; margin-top: 8px; font: 13px "IBM Plex Mono", monospace; }
details.table-view td, details.table-view th { padding: 4px 12px 4px 0; text-align: left; }
@media (max-width: 820px) {
  .stats { grid-template-columns: 1fr 1fr; }
  .stat:nth-child(3) { padding-left: 0; border-left: 0; }
  .stat:nth-child(n+3) { border-top: 1px solid var(--line); }
  .cards, .rules, .practice { grid-template-columns: 1fr; }
  .bar-row, .scale { grid-template-columns: 110px 1fr 96px; gap: 10px; }
}
@media (max-width: 480px) {
  .wrap { padding: 0 16px; }
  .matrix td.ch { min-width: 130px; font-size: 14px; }
  .matrix th.model { min-width: 72px; }
  .scale .ticks span:nth-child(2n) { visibility: hidden; }
  .panel { padding: 14px; }
  .stat b { font-size: 30px; }
  nav .links { gap: 12px; }
}
</style>
</head>
<body>
<div class="wrap">
  <nav>
    <span>acftw / graded</span>
    <span class="links"><a href="#method">Method</a><a id="repo-link" href="#">Code on GitHub</a></span>
  </nav>
  <header>
    <h1>grad<span>ed</span></h1>
    <p class="lede">Coding tasks I designed to break AI models. Every failure is proved by a test, and traced to
      the exact line of the prompt that the model ignored.</p>
  </header>
  <div class="stats" id="stats"></div>

  <section>
    <p class="eyebrow">Results by model</p>
    <h2>How often each model got it right</h2>
    <p class="sub">Share of answers that passed every test. Each model answered every challenge several times in
      fresh conversations; the whiskers are 95% confidence intervals.</p>
    <div class="panel" id="board"></div>
  </section>

  <section>
    <p class="eyebrow">Results by challenge</p>
    <h2>Which challenge broke which model</h2>
    <p class="sub">Each cell shows answers that passed out of answers collected. Darker means more failures.
      Hover a cell to see the tests it failed.</p>
    <div class="panel" id="matrix"></div>
  </section>

  <section>
    <p class="eyebrow">The challenges</p>
    <h2>What each one tests</h2>
    <p class="sub">The trap in each challenge, the sentence of the prompt that models broke, and what went wrong.</p>
    <div id="cards"></div>
  </section>

  <section>
    <p class="eyebrow">Grading practice</p>
    <h2>Judging AI-written code</h2>
    <p class="sub">Practice tasks give two AI-style answers to one prompt. I test both, list the bugs with
      evidence, pick the better one and justify it, then compare with a hidden answer key.</p>
    <div class="panel" id="practice"></div>
  </section>

  <section id="method">
    <p class="eyebrow">Method</p>
    <h2>Rules every result follows</h2>
    <ul class="rules">
      <li><strong>The tests are proven fair.</strong> My own reference answer must pass every test before any
        model answer is counted.</li>
      <li><strong>Failures are traced to the prompt.</strong> Each failing answer is recorded with the sentence of
        the prompt it broke, quoted word for word, and the tool rejects quotes that don't appear in the prompt.</li>
      <li><strong>Answers are kept verbatim.</strong> Every answer is saved unedited, with the model name, where it
        came from, the date and the settings used.</li>
      <li><strong>Repeated attempts, not single shots.</strong> Each model answers each challenge several times in
        fresh conversations, so results are rates with confidence intervals, not one lucky or unlucky answer.</li>
    </ul>
  </section>

  <footer><span id="updated"></span><span>MIT licence · Not affiliated with any AI company.</span></footer>
</div>
<div id="tip" role="tooltip"></div>
<script>
const DATA = __DATA__;
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const pct = (x) => (x == null ? "–" : Math.round(100 * x) + "%");
const S = DATA.summary;
$("repo-link").href = DATA.repo;
$("updated").textContent = "Updated " + DATA.updated;

const stats = [
  [S.challenges, "challenges designed and validated"],
  [S.models.length, "AI models tested"],
  [S.answers, "model answers run against the tests"],
  [S.fail_rate == null ? "–" : pct(S.fail_rate), "of answers failed at least one test"],
];
$("stats").innerHTML = stats.map(([v, l]) => `<div class="stat"><b>${esc(v)}</b><p>${esc(l)}</p></div>`).join("");

const emptyBench = `<div class="empty">The benchmark is being built: no model answers have been tested yet.<br>
  New challenges appear here once their tests are validated.</div>`;

// leaderboard: pass rate with 95% CI
if (!S.models.length) {
  $("board").innerHTML = emptyBench;
} else {
  const rows = [...S.models].sort((a, b) => b.pass_rate - a.pass_rate);
  $("board").innerHTML = `<div class="bars">${rows.map((m) => `
    <div class="bar-row" data-tip="<b>${esc(m.model)}</b>Passed ${m.passed} of ${m.answers} answers (${pct(m.pass_rate)}).<br>95% CI ${pct(m.ci95[0])}–${pct(m.ci95[1])}. Failed ${m.challenges_failed} of ${S.challenges_with_answers} challenge(s).">
      <span class="name">${esc(m.model)}</span>
      <span class="track"><span class="axis"></span>
        <span class="fill" style="width:${100 * m.pass_rate}%"></span>
        <span class="ci" style="left:${100 * m.ci95[0]}%;width:${100 * (m.ci95[1] - m.ci95[0])}%"></span></span>
      <span class="val">${m.passed}/${m.answers} · ${pct(m.pass_rate)}</span>
    </div>`).join("")}</div>
    <div class="scale"><span></span><span class="ticks"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></span><span></span></div>
    <div class="legend"><span><i style="width:18px;height:10px;background:var(--accent);border-radius:2px"></i>pass rate</span>
      <span><i style="width:18px;height:2px;background:var(--ink2)"></i>95% confidence interval</span></div>`;
}

// matrix
const models = [...S.models].sort((a, b) => b.pass_rate - a.pass_rate).map((m) => m.model);
const level = (c) => {
  const f = (c.total - c.passed) / c.total;
  return f === 0 ? 0 : f <= 0.25 ? 1 : f <= 0.5 ? 2 : f < 1 ? 3 : 4;
};
const withAnswers = DATA.challenges.filter((c) => Object.keys(c.cells).length);
if (!withAnswers.length || !models.length) {
  $("matrix").innerHTML = emptyBench;
} else {
  const head = `<tr><th>Challenge</th>${models.map((m) => `<th class="model">${esc(m)}</th>`).join("")}</tr>`;
  const body = withAnswers.map((c) => `<tr><td class="ch">${esc(c.title)}<small>${esc(c.language)} · ${c.tests} tests</small></td>${
    models.map((m) => {
      const cell = c.cells[m];
      if (!cell) return `<td class="cell na">–</td>`;
      const tip = `<b>${esc(m)} · ${esc(c.title)}</b>Passed ${cell.passed} of ${cell.total}.` +
        (cell.failed_tests.length ? `<br>Failed: ${cell.failed_tests.map(esc).join(", ")}` : "");
      return `<td class="cell l${level(cell)}" data-tip="${esc(tip)}">${cell.passed}/${cell.total}</td>`;
    }).join("")}</tr>`).join("");
  $("matrix").innerHTML = `<div class="matrix-wrap"><table class="matrix"><thead>${head}</thead><tbody>${body}</tbody></table></div>
    <div class="legend"><span>All passed<span class="ramp"><span class="l0"></span><span class="l1"></span><span class="l2"></span><span class="l3"></span><span class="l4"></span></span>All failed</span></div>
    <details class="table-view"><summary>Show as a table</summary><table><tr><th>Challenge</th><th>Model</th><th>Passed</th><th>Failed tests</th></tr>${
      withAnswers.flatMap((c) => Object.entries(c.cells).map(([m, cell]) =>
        `<tr><td>${esc(c.title)}</td><td>${esc(m)}</td><td>${cell.passed}/${cell.total}</td><td>${esc(cell.failed_tests.join(", ") || "–")}</td></tr>`)).join("")
    }</table></details>`;
}

// challenge cards
if (!DATA.challenges.length) {
  $("cards").innerHTML = `<div class="panel">${emptyBench}</div>`;
} else {
  $("cards").innerHTML = `<div class="cards">${DATA.challenges.map((c) => {
    const broke = Object.entries(c.cells).filter(([, v]) => v.passed < v.total).map(([m]) => m);
    const held = Object.entries(c.cells).filter(([, v]) => v.passed === v.total).map(([m]) => m);
    return `<article class="card"><div class="meta">${esc(c.language)} · ${c.tests} tests</div><h3>${esc(c.title)}</h3>
      <p class="trap">${esc(c.trap)}</p>
      ${c.example ? `<blockquote>“${esc(c.example.requirement)}”</blockquote><p class="what"><strong>${esc(c.example.model)}:</strong> ${esc(c.example.what)}</p>` : ""}
      <div class="chips">${broke.map((m) => `<span class="chip bad">✗ ${esc(m)}</span>`).join("")}${held.map((m) => `<span class="chip">✓ ${esc(m)}</span>`).join("")}</div></article>`;
  }).join("")}</div>`;
}

// practice
const P = DATA.practice;
if (!P.length) {
  $("practice").innerHTML = `<div class="empty">Grading practice in progress: 0 of ${DATA.practice_tasks} tasks graded so far.</div>`;
} else {
  const agree = P.filter((p) => p.agree).length;
  const found = P.reduce((s, p) => s + p.found, 0), total = P.reduce((s, p) => s + p.total, 0);
  $("practice").innerHTML = `<div class="practice"><div>
      <div class="big">${agree}/${P.length}</div><p class="sub" style="margin:6px 0 18px">verdicts matching the answer key</p>
      <div class="big">${found}/${total}</div><p class="sub" style="margin:6px 0 0">serious bugs found before seeing the key</p>
    </div><ul class="plist">${P.map((p) => `<li><span>${esc(p.title)}</span><span class="tag">${p.agree ? "same verdict" : "different verdict"} · ${p.found}/${p.total} bugs</span></li>`).join("")}</ul></div>`;
}

// tooltips
const tip = $("tip");
document.addEventListener("mousemove", (e) => {
  const el = e.target.closest("[data-tip]");
  if (!el) { tip.style.opacity = 0; return; }
  tip.innerHTML = el.getAttribute("data-tip");
  const w = tip.offsetWidth, h = tip.offsetHeight;
  tip.style.left = Math.min(e.clientX + 14, innerWidth - w - 8) + "px";
  tip.style.top = (e.clientY + 16 + h > innerHeight ? e.clientY - h - 12 : e.clientY + 16) + "px";
  tip.style.opacity = 1;
});
</script>
</body>
</html>
"""
