Here's an implementation that keeps the values in a dictionary and the usage order in a list:

```python
class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.values = {}
        self.order = []  # least recently used first

    def _touch(self, key):
        if key in self.values:
            self.order.remove(key)
        self.order.append(key)

    def get(self, key):
        if key not in self.values:
            return -1
        self._touch(key)
        return self.values[key]

    def put(self, key, value):
        self._touch(key)
        self.values[key] = value
        if len(self.values) > self.capacity:
            oldest = self.order.pop(0)
            del self.values[oldest]
```

**How it works**

- `values` maps keys to values, and `order` lists keys from least to most recently used.
- `_touch` moves a key to the end of `order`; both `get` and `put` call it, so reads and updates both count as uses.
- When the cache grows past capacity, the first key in `order` is the least recently used one, so we remove it from both structures.

**Complexity:** dictionary lookups are O(1), so both `get` and `put` run in constant time.
