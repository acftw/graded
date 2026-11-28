# How to grade a task

This is the routine to practise until it's automatic. Real assessments give you a prompt,
one or two AI answers and a text box; this kit adds tests and a key so you can find out
whether your routine actually catches the problems.

## Before you read the answers

**1. Turn the prompt into a checklist.** Write down every requirement, including the
small ones: input format, output format, edge cases it names, size limits, and qualifier
words such as "sorted", "case-insensitive", "at most once" or "standard library only".
Most real bugs hide in these.

**2. Write tests from the checklist first.** Start with the prompt's own example. Then one
test per edge case the prompt mentions. Then the edge cases it doesn't mention: empty
input, one element, duplicates, very large input, negative numbers, the extremes of the
type.

Writing tests *before* reading the answers stops you from testing only what the answer
already handles.

## Reading the answers

**3. Run your tests on both:** `graded run 3`. A failure is a finding; a pass is not proof.

**4. Read every line of code, slowly.** Ask of each condition: what happens on the
boundary? `<` versus `<=` decides half of all bugs.

**5. Check every claim in the explanation.** Treat each sentence as something to verify:
"this runs in O(n)", "this is thread-safe", "negative numbers are handled", "this never
divides by zero". Write a test that tries to prove it false.

**6. Check what the code does beyond its return value.** Side effects on the data it was
given or on global state, how much it reads and holds in memory, what it touches on disk
or the network, and how it behaves on hostile input.

## Deciding

**7. List issues with severities** (see [RUBRIC.md](RUBRIC.md)). Give each one evidence.

**8. Choose the verdict.** Wrong results beat everything else, so ask "which answer would
hurt a user more?" before "which code is nicer?".

**9. Write the justification.** One template that works:

> **B is slightly better.** A raises `IndexError` when the value is missing, a case the
> prompt names, because it reads `items[lo]` without checking `lo < len(items)`; my test
> `test_value_missing` shows it. A's explanation also claims missing values return -1. B
> handles that case, but when the value repeats it returns the last match instead of the
> first (`test_duplicates`), which breaks the "first index" requirement. Both are wrong on
> a stated case; A's crash is worse than B's wrong index, but only slightly, because B's
> bug is silent and harder to notice.

**10. Only then reveal the key.** Read the key's reasoning even when you agreed. The
"probably missed" list is where your routine has a gap.

## Write your own answer

`graded ideal 3` runs the answer you write in `ideal.md` against your tests and the
key's hidden tests. Writing a clean, correct, well-explained answer is the other half of
an AI trainer's job. Keep the explanation honest: state the complexity you actually
achieve.

## Design your own tasks

`graded new "Title"` creates an empty task. A good task:

- has a precise prompt with at least one requirement that is easy to miss;
- sits where models commonly slip: off-by-one boundaries, tie-breaking rules, mutation of
  inputs, laziness, Unicode, integer limits, security checks, false complexity claims;
- has a reason to exist beyond being hard: it tests one idea clearly.

Collect two answers from real models, grade them, and write your own key in the
`notes` of your grade.

## Rules worth keeping

- **Write the grades yourself.** Platforms disqualify AI-written judgments, and the point
  here is to build your judgment.
- **One task in one sitting.** Practise the focus the real test needs.
- **Regrade later.** A week after a reveal, regrade a few tasks from scratch without
  looking at your old file. How often you agree with yourself is a measure of consistency.
