A `Counter` plus a sort with a two-part key does this neatly:

```python
from collections import Counter


def top_k_frequent(words, k):
    counts = Counter(words)
    ranked = sorted(counts, key=lambda w: (-counts[w], w))
    return ranked[:k]
```

**Why it works**

- `Counter(words)` counts every word in one pass.
- Sorting by `(-count, word)` puts higher counts first, and for equal counts it falls back to alphabetical order, which is exactly the tie-breaking rule.
- Slicing `[:k]` keeps the top k.

**Complexity:** counting is O(N) over the input list. Because we only keep the top k items, the sort costs O(n log k), so the overall time is O(N + n log k).

```text
>>> top_k_frequent(["i", "love", "code", "i", "love", "python"], 2)
['i', 'love']
```
