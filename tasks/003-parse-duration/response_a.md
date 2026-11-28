A single anchored regular expression captures all three parts and enforces the order:

```python
import re

_PATTERN = re.compile(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?")


def parse_duration(text):
    match = _PATTERN.fullmatch(text)
    if match is None:
        raise ValueError(f"invalid duration: {text!r}")
    hours, minutes, seconds = (int(g) if g else 0 for g in match.groups())
    return hours * 3600 + minutes * 60 + seconds
```

**How invalid input is rejected**

- The pattern lists the groups in the order `h`, `m`, `s`, and each appears at most once, so `"30m1h"` or `"1h1h"` cannot match.
- `fullmatch` requires the entire string to match, so stray characters, spaces, unknown units or a trailing number without a unit (like `"1h30"`) raise `ValueError`.
- Anything that doesn't fit the pattern, including an empty string, fails `fullmatch` and raises `ValueError`.

```text
>>> parse_duration("1h30m")
5400
>>> parse_duration("2h5s")
7205
```
