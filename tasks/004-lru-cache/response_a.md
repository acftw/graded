Python's `OrderedDict` remembers insertion order and can move keys to the end in O(1), which makes it a natural fit:

```python
from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return -1
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        self.data[key] = value
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)
```

**How recency is tracked**

- The `OrderedDict` is kept in order from least recently used (front) to most recently used (back).
- `get` calls `move_to_end`, marking the key as the most recent.
- `put` writes the value, which places the key at the most-recent end, and then evicts from the front with `popitem(last=False)` if we're over capacity.

**Complexity:** `move_to_end`, assignment and `popitem` are all O(1), so both operations are O(1).
