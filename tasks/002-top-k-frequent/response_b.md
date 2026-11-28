The efficient approach is a heap of size k, which `heapq.nlargest` gives us directly:

```python
import heapq
from collections import Counter


def top_k_frequent(words, k):
    counts = Counter(words)
    return heapq.nlargest(k, counts.keys(), key=counts.get)
```

**How it works**

1. `Counter` builds a word → frequency map in O(N).
2. `heapq.nlargest(k, ..., key=counts.get)` keeps a heap of only k candidates while scanning the n distinct words, so it runs in O(n log k).
3. `nlargest` is stable: when two words have the same count, the one seen earlier is kept first, so ties come out in a consistent order.

**Overall complexity:** O(N + n log k) time and O(n) space, which meets the target.

```text
>>> top_k_frequent(["the", "day", "is", "sunny", "the", "the", "sunny", "is", "is"], 2)
['the', 'is']
```
