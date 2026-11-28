`itertools.islice` lets us pull exactly `n` items at a time from a single shared iterator:

```python
from itertools import islice


def chunked(iterable, n):
    if n < 1:
        raise ValueError("n must be at least 1")
    iterator = iter(iterable)
    while chunk := list(islice(iterator, n)):
        yield chunk
```

**Example**

```text
>>> list(chunked("abcdefg", 3))
[['a', 'b', 'c'], ['d', 'e', 'f'], ['g']]
```

**Why it's lazy**

- `iter(iterable)` creates one iterator that every chunk draws from, so no item is read twice.
- `islice(iterator, n)` takes at most `n` items, and only when the next chunk is requested.
- When the iterator is exhausted, `islice` returns nothing, the list is empty, and the loop stops.

So it only ever holds one chunk in memory and works on infinite iterators such as `itertools.count()`.
