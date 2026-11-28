# graded

[![CI](https://github.com/acftw/graded/actions/workflows/ci.yml/badge.svg)](https://github.com/acftw/graded/actions)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)

**Practice for grading AI-written code, the core job of an AI-training programmer.**

Each task is a coding prompt and two answers written the way AI models write them:
confident, tidy, with an explanation, and with at least one real problem. You test both,
score them, list the bugs with evidence, choose the better one and justify it in writing.
Then you compare your grade with a hidden answer key, and run your own ideal answer
against the hidden tests.

```text
$ graded run 12          # an example task of your own, not one of the eight below
Task 012: First index of a value in a sorted list
  test                   A         B
  test_prompt_example    pass      pass
  test_value_missing     ERROR     pass
  test_duplicates        pass      FAIL
    A / test_value_missing: IndexError: list index out of range
    B / test_duplicates: assertion failed

$ graded reveal 12
Preferred answer:   you B, key B (slightly)  -> agree
Serious issues:     you found 2 of 3
```

## Why

AI-training roles for programmers list the same four duties:

1. evaluate AI-generated code for accuracy, performance and clarity;
2. write feedback that explains each judgment;
3. write clear, correct code with detailed explanations;
4. design coding problems that challenge models.

`graded` practises each one: `run` and `check` for the first, the justification for the
second, `ideal` for the third and `new` for the fourth.

## The tasks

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

The table names topics only; finding the problems is the exercise.

Every answer key is checked automatically: each hidden test must fail on exactly the
answers the key says it does (`scripts/verify_keys.py`, run in CI). The keys are stored
base64-encoded so you can't read them by accident.

## Use it

Needs Python 3.11+ and, for the C++ tasks, a C++17 compiler (`xcode-select --install` on a
Mac).

```bash
git clone https://github.com/acftw/graded.git
cd graded
uv venv --python 3.12 && source .venv/bin/activate
uv pip install -e ".[dev]"

graded list          # all tasks and your progress
graded start 1       # creates my_tests.py, grade.toml and ideal.md in tasks/001-*/
graded run 1         # your tests against answer A and answer B
graded check 1       # is the grade complete, and does your evidence hold?
graded reveal 1      # compare with the key
graded ideal 1       # your own answer against all tests
graded stats         # agreement with the keys so far
```

Read [GUIDE.md](GUIDE.md) before the first task, and [RUBRIC.md](RUBRIC.md) for the
scoring rules.

## How it works

- **Isolated runs.** Each test runs in its own process with a 5-second limit, so an
  answer that hangs fails that test instead of freezing everything.
- **Evidence is checked.** A critical or major correctness or security issue must cite one
  of your tests, and `graded check` reruns it to confirm it really fails on that answer.
- **Consistency warnings.** If you prefer the answer your own issues weigh against, or the
  one with the lower scores, `check` asks you to explain why.
- **First reveal counts.** `stats` records your first comparison with the key, not later
  ones.

```bash
pytest                         # tests for the tool itself
python scripts/verify_keys.py  # SPOILERS: confirms every key against the answers
```

## Licence

MIT. Not affiliated with any AI-training company.
