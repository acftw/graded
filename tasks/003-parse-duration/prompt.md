Write a Python function `parse_duration(text)` that converts strings such as `"1h30m"`, `"45s"` or `"2h5s"` into a total number of seconds (an `int`).

Rules:

- The units are `h`, `m` and `s`. They must appear in that order, each at most once, and each must directly follow a non-negative integer.
- At least one unit is required.
- No spaces are allowed.
- Raise `ValueError` for anything else, including an empty string, unknown units, a number with no unit, or units out of order (for example `"30m1h"`).

Explain how your function rejects invalid input.
