# The benchmark: coding tasks that break AI models

You design a coding challenge, write the tests and a reference answer, then collect
answers from real models and run them. The result is a public record of which models
failed which challenges, with every failure proved by a test and traced to a sentence of
the prompt.

## The rules (enforced by `graded bench run`)

1. **Your reference answer passes every test.** If it doesn't, the challenge doesn't count.
   This is what makes a model failure meaningful: the test is achievable.
2. **Every failing answer is explained** in `failures.toml`.
3. **Every explanation quotes the prompt word for word.** A model only "fails" for breaking
   a requirement the prompt actually states, never for missing one you only had in your
   head. The tool rejects quotes that aren't in `prompt.md`.
4. **Answers are saved verbatim** with the model, the source, the date and the settings.
5. **Several attempts per model** (3 is a good number), each in a fresh conversation, so
   one unlucky answer doesn't decide a result.

## Workflow

```bash
graded bench new "Merge two sorted linked lists in place"   # creates bench/challenges/C001-.../
```

Then, inside the new folder:

1. **`prompt.md`**: the exact request. Be precise about inputs, outputs, edge cases and
   limits. Hide nothing, trick nothing: the challenge should be fair to a careful human.
2. **`challenge.toml`**: set `entry` (the function or class the tests import) and `trap`
   (one sentence on the easy-to-miss requirement; it's shown on the website).
3. **`tests.py`** (Python) or **`cases/NAME.in` + `NAME.out`** (C++): test every sentence of
   the prompt, not just the trap.
4. **`ideal.md`**: your reference answer, with a short explanation.

```bash
graded bench run 1        # your ideal answer must pass every test
```

### Collecting answers

**From a chat app (free).** Open a new chat each time.

```bash
graded bench prompt 1 | pbcopy                                   # copy the prompt, paste it into the chat
pbpaste | graded bench paste 1 --model gpt-5 --via chatgpt.com   # copy the whole reply, then save it
```

Use the model name the app shows, and the same name every time for the same model.

**Through an API (reproducible).** Any OpenAI-compatible service works; OpenRouter gives
one key for most models. Costs depend on the model, so check prices before collecting.

```bash
export GRADED_API_KEY=...            # never commit this
graded bench collect 1 --model openai/gpt-5 --samples 3
```

### Explaining failures

```bash
graded bench run 1        # shows which answers fail which tests
```

For every failing answer, add to `failures.toml`:

```toml
[[failure]]
answer = "gpt-5__2"
requirement = "Booleans are not numbers and must be ignored."
what = "isinstance(True, int) is True, so booleans pass the filter and True adds 1."
```

Read the failing code before writing `what`: the reason is not always the obvious one.
If a model's answer is actually right and your test is wrong, fix the test, and re-run
every answer.

### Publishing

```bash
graded bench table        # pass rates per model, with 95% confidence intervals
graded site               # rebuilds site/index.html
git add -A && git commit -m "C001: results" && git push
```

## Designing challenges that work

A good challenge is **fair, specific and realistic**: a careful developer would get it
right by reading the prompt closely, but a quick reading misses something. Places where
models commonly slip:

- **Boundaries:** `<` against `<=`, inclusive against exclusive ranges, empty input, one
  element, the largest and smallest values of a type.
- **Qualifier words:** "stable", "strictly", "case-insensitive", "at most once", "in place",
  "without modifying the input".
- **Language corners:** Python's `bool` being an `int`, mutable default arguments, integer
  division with negatives, float rounding, Unicode that isn't ASCII, C++ integer overflow
  and signed/unsigned comparison.
- **Output format:** exact spacing, trailing newlines, the order of ties.
- **Efficiency limits:** an input size where the obvious O(n²) answer times out.
- **Security:** paths, untrusted input, injection.

Avoid challenges that only test obscure trivia, depend on unstated preferences, or are
ambiguous: a failure caused by an unclear prompt says nothing about the model.

A finished benchmark of 15–20 challenges across 3–4 models is a strong result. Expect
many challenges to break no model at all: that is a result too, and the tool counts it.
