Converting the input to a list first keeps the slicing logic simple:

```python
def chunked(iterable, n):
    if n < 1:
        raise ValueError("n must be at least 1")
    items = list(iterable)
    for i in range(0, len(items), n):
        yield items[i:i + n]
```

**Example**

```text
>>> list(chunked(range(7), 3))
[[0, 1, 2], [3, 4, 5], [6]]
```

**Why it's lazy:** `chunked` is a generator, so nothing happens until you start iterating, and each chunk is produced only when the caller asks for the next one. That means it works fine with large inputs.
