---
model: example-model
via: hand-written illustration, not a real model
collected: 2026-11-30
settings: n/a
---
Filter for numeric types and add them up:

```python
def sum_numbers(values):
    return sum(v for v in values if isinstance(v, (int, float)))
```

Strings, `None` and booleans are skipped because they aren't numeric types.
