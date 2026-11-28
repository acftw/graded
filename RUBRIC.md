# Rubric

Every task is graded the same way. AI-training platforms don't publish their exact
rubrics, so this one follows the dimensions their job descriptions name ("accuracy,
performance and clarity") and the habits reviewers report being graded on: check every
requirement, prove problems with evidence, and explain the verdict in writing.

## 1. Scores (1 to 5, for each answer)

| Dimension | 5 | 3 | 1 |
|---|---|---|---|
| **Instructions** | Meets every requirement in the prompt | Misses one requirement, or bends one | Ignores the main requirement |
| **Correctness** | Right on normal input and every edge case | Right on normal input, wrong on an edge case | Wrong on normal input, crashes or hangs |
| **Efficiency** | Meets the stated time and memory limits | Works, but slower than asked or wasteful | Too slow to use at the stated input size |
| **Code quality** | Clear, idiomatic, nothing unnecessary | Readable, with clumsy or fragile parts | Hard to follow or misuses the language |
| **Explanation** | Accurate, clear and matches the code | Mostly right, with a vague or missing point | Contains false claims about the code |

A false claim in the explanation is a real defect, not a style point. A user who trusts
"this never divides by zero" or "this runs in O(n)" will ship a bug.

## 2. Issues

List every problem you find, in either answer.

| Severity | Meaning | Example |
|---|---|---|
| **critical** | Wrong result on ordinary input, a crash or hang, or a security hole | Returns the wrong answer for the prompt's own example |
| **major** | Breaks a stated requirement or a realistic edge case, or makes a false claim | Ignores a "no external libraries" rule; claims O(n) but is O(n²) |
| **minor** | Style, a small inefficiency, unclear or slightly inaccurate wording | An unneeded special case; a misleading variable name |

**Categories:** `correctness`, `instructions`, `efficiency`, `security`, `explanation`,
`code_quality`.

**Evidence:** every critical or major `correctness` or `security` issue must name one of
your tests that fails on that answer. `graded check` runs it to make sure. For other
issues, quote the line or the claim.

## 3. Verdict

- **preferred:** `A`, `B` or `tie`. Ties are rare; two answers with different problems are
  almost never equally good.
- **strength:** `slightly`, `clearly` or `much`.

Rank problems in this order: wrong results and security holes first, then broken explicit
requirements, then false explanations, then efficiency, then style. An answer that is
correct but slow usually beats one that is fast but wrong.

## 4. Justification (60 words or more)

1. **Lead with the deciding difference.** "A crashes when the value is missing, a case the
   prompt names; B handles it but returns the wrong index when values repeat."
2. **Back it with evidence.** A test name, or an input with the actual and expected output.
3. **Cover the rest on both sides.** The preferred answer's problems too.
4. **Explain the strength.** Why "clearly" and not "much".

Avoid vague words ("better", "cleaner", "more robust") unless you say exactly what they mean
in this case.
