Implement an `LRUCache` class in Python with these methods:

- `__init__(self, capacity)`: capacity is at least 1.
- `get(self, key)`: return the value for `key`, or `-1` if it is missing. A successful `get` counts as a use of the key.
- `put(self, key, value)`: insert or update the key. An update also counts as a use. If the insert pushes the cache over capacity, evict the least recently used key.

Both operations must run in O(1) average time. Explain how your implementation tracks recency.
