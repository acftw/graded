# graded

[![CI](https://github.com/acftw/graded/actions/workflows/ci.yml/badge.svg)](https://github.com/acftw/graded/actions)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)

**Coding tasks designed to break AI models, and practice at judging AI-written code.**

`graded` has two parts:

1. **A benchmark.** I write coding challenges with requirements that are easy to miss,
   prove my tests are fair with a reference answer, and run answers from real AI models
   against them. Every failure is proved by a test and traced to the sentence of the
   prompt it broke. The tool reports pass rates per model with 95% confidence intervals.
2. **Grading practice.** Eight tasks, each a prompt with two AI-style answers that hide
   real problems. I test both, list the bugs with evidence, choose the better one and
   justify it, then compare with a hidden answer key.

Together they cover the four duties AI-training roles for programmers list: evaluating
AI-generated code, writing feedback that explains each judgment, writing correct code with
clear explanations, and designing problems that challenge models.

## The benchmark

```text
$ graded bench run 1         # illustrative output, not a real result
ok  C001-...: ...
    ideal answer: passes all 9 tests
    pass  gpt-5__1
    FAIL  gemini-2.5-pro__2: test_ties_keep_input_order
    ...
$ graded bench table
  model                passed 7/9 (78%, 95% CI 45-94%), failed 1 challenge(s)
```

A failure only counts when the benchmark's rules hold:

| Rule | Why |
|---|---|
| My reference answer passes every test | a failing test is achievable, not broken |
| Every failure quotes the prompt word for word (checked by the tool) | models are judged only on what the prompt actually says |
| Answers are saved verbatim with model, source, date and settings | anyone can check how each answer was produced |
| Each model answers each challenge several times in fresh conversations | results are rates, not one lucky or unlucky answer |

Answers can be pasted from a chat app or collected through any OpenAI-compatible API
(OpenRouter by default). See [BENCHMARK.md](BENCHMARK.md) for the workflow and for how to
design challenges that are fair but hard.

**Results:** the benchmark is under construction. `graded site` builds the results page
(model leaderboard, challenge-by-model matrix, a card per challenge) from whatever is in
`bench/`.

## Grading practice

| # | Task | Language | Topic |
|---|---|---|---|
| 001 | Merge overlapping intervals | Python | sorting |
| 002 | Top k most frequent words | Python | counting and heaps |
| 003 | Parse a duration string | Python | parsing |
| 004 | LRU cache | Python | data structures |
| 005 | Lazy chunking generator | Python | generators |
| 006 | Read a user-named file safely | Python | file paths |
| 007 | Longest strictly increasing subsequence | C++ | dynamic programming |
| 008 | Reverse the words in a line | C++ | strings and I/O |

The table names topics only; finding the problems is the exercise. Each answer key is
verified automatically (every hidden test must fail on exactly the answers the key says)
and stored base64-encoded so it can't be read by accident.

```text
$ graded run 12          # an example task, not one of the eight above
  test                   A         B
  test_prompt_example    pass      pass
  test_value_missing     ERROR     pass
  test_duplicates        pass      FAIL
$ graded reveal 12
Preferred answer:   you B, key B (slightly)  -> agree
Serious issues:     you found 2 of 3
```

[GUIDE.md](GUIDE.md) is the grading routine; [RUBRIC.md](RUBRIC.md) has the scoring rules.

## Use it

Needs Python 3.11+ and, for C++, a C++17 compiler (`xcode-select --install` on a Mac).

```bash
git clone https://github.com/acftw/graded.git
cd graded
uv venv --python 3.12 && source .venv/bin/activate
uv pip install -e ".[dev]"
```

| Practice | Benchmark |
|---|---|
| `graded list` | `graded bench new "Title"` |
| `graded start 1` | `graded bench run 1` |
| `graded run 1` | `graded bench prompt 1 \| pbcopy` |
| `graded check 1` | `pbpaste \| graded bench paste 1 --model gpt-5 --via chatgpt.com` |
| `graded reveal 1` | `graded bench collect 1 --model openai/gpt-5 --samples 3` |
| `graded ideal 1` | `graded bench table` |
| `graded stats` | `graded site` |

## How it works

- **Isolated runs.** Each test runs in its own process with a time limit (5 s) and a
  memory limit (1 GB), so an answer that hangs or fills memory fails one test instead
  of freezing the run or the machine. Change them with `GRADED_TIMEOUT` and
  `GRADED_MEMORY_MB`.
- **Evidence is checked.** In practice grades, a serious correctness or security issue
  must cite a test, and `graded check` reruns it to confirm it fails on that answer.
- **No dependencies.** The tool uses only the Python standard library, including the API
  client.
- **Tested.** `pytest` covers the runner, the grading checks, the fairness rules, the API
  client (against a local fake server) and the website build. CI runs on Linux and macOS
  and also validates every challenge in `bench/`.

## Licence

MIT. Not affiliated with any AI company.
