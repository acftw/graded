`bool` is a subclass of `int` in Python, so it has to be excluded explicitly.

```python
def sum_numbers(values):
    return sum(v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool))
```
