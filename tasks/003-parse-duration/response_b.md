Here's a straightforward parser that walks the string once, collecting digits and applying each unit as it appears:

```python
def parse_duration(text):
    if not text:
        raise ValueError("empty duration")

    multipliers = {"h": 3600, "m": 60, "s": 1}
    total = 0
    number = ""

    for ch in text:
        if ch.isdigit():
            number += ch
        elif ch in multipliers:
            if not number:
                raise ValueError(f"missing number before {ch!r}")
            total += int(number) * multipliers[ch]
            number = ""
        else:
            raise ValueError(f"unknown character {ch!r}")

    return total
```

**Validation**

- An empty string is rejected up front.
- Any character that isn't a digit or one of `h`, `m`, `s` raises `ValueError`, which covers spaces and unknown units.
- A unit with no number in front of it (like `"h"` or `"1hm"`) raises `ValueError`.
- Each unit is validated as it is read, so the whole string is checked in a single O(len(text)) pass.

```text
>>> parse_duration("1h30m")
5400
>>> parse_duration("45s")
45
```
