"""Your tests for task 004: LRU cache

`solution` holds the code from the response being tested. Every test_ function
runs on its own against response A and against response B, with a time limit,
so an infinite loop only fails that one test.

Start with the prompt's own example, then the edge cases the prompt mentions,
then the ones it doesn't.

Rules from the prompt:
  1. LRUCache(capacity), capacity >= 1.
  2. get(key) returns the value, or -1 if missing; a successful get is a use.
  3. put(key, value) inserts or updates; an update is a use.
  4. An insert that pushes the cache over capacity evicts the least recently
     used key (so the cache holds exactly `capacity` keys, not fewer).
  5. get and put run in O(1) average time.
  6. The explanation says how recency is tracked.
"""

import random
from collections import OrderedDict

from solution import LRUCache  # noqa: F401


class Reference:
    """Straight from the prompt, using OrderedDict as the recency list."""

    def __init__(self, capacity):
        self.capacity = capacity
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return -1
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = value
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)


# --- Rules 2 and 3: basic behaviour ------------------------------------------

def test_put_then_get():
    cache = LRUCache(2)
    cache.put(1, 100)
    cache.put(2, 200)
    assert cache.get(1) == 100
    assert cache.get(2) == 200


def test_missing_key_returns_minus_one():
    cache = LRUCache(2)
    assert cache.get(1) == -1
    cache.put(1, 100)
    assert cache.get(2) == -1


def test_update_changes_value():
    cache = LRUCache(2)
    cache.put(1, 100)
    cache.put(1, 111)
    assert cache.get(1) == 111


# --- Rule 4: eviction ---------------------------------------------------------

def test_evicts_least_recently_used():
    cache = LRUCache(2)
    cache.put(1, 100)
    cache.put(2, 200)
    cache.put(3, 300)          # 1 is least recently used
    assert cache.get(1) == -1
    assert cache.get(2) == 200
    assert cache.get(3) == 300


def test_holds_exactly_capacity_keys():
    cache = LRUCache(3)
    for k in (1, 2, 3):
        cache.put(k, k * 100)
    assert [cache.get(k) for k in (1, 2, 3)] == [100, 200, 300]


def test_capacity_one():
    cache = LRUCache(1)
    cache.put(1, 100)
    cache.put(2, 200)
    assert cache.get(1) == -1
    assert cache.get(2) == 200
    cache.put(2, 222)
    assert cache.get(2) == 222


# --- Rules 2 and 3: what counts as a use --------------------------------------

def test_get_counts_as_use():
    cache = LRUCache(2)
    cache.put(1, 100)
    cache.put(2, 200)
    assert cache.get(1) == 100  # now 2 is least recently used
    cache.put(3, 300)
    assert cache.get(2) == -1
    assert cache.get(1) == 100
    assert cache.get(3) == 300


def test_update_counts_as_use():
    cache = LRUCache(2)
    cache.put(1, 100)
    cache.put(2, 200)
    cache.put(1, 111)           # now 2 is least recently used
    cache.put(3, 300)
    assert cache.get(2) == -1
    assert cache.get(1) == 111
    assert cache.get(3) == 300


def test_update_at_capacity_does_not_evict():
    # An update doesn't add a key, so it can't push the cache over capacity.
    cache = LRUCache(2)
    cache.put(1, 100)
    cache.put(2, 200)
    cache.put(1, 111)
    assert cache.get(1) == 111
    assert cache.get(2) == 200


def test_missed_get_changes_nothing():
    cache = LRUCache(2)
    cache.put(1, 100)
    cache.put(2, 200)
    assert cache.get(99) == -1  # must not insert 99 or reorder anything
    cache.put(3, 300)
    assert cache.get(1) == -1
    assert cache.get(2) == 200
    assert cache.get(3) == 300


# --- Values and keys the prompt allows ----------------------------------------

def test_falsy_values_are_returned():
    # A stored 0 or "" is a hit, not a miss.
    cache = LRUCache(4)
    cache.put("zero", 0)
    cache.put("empty", "")
    cache.put("false", False)
    cache.put("none", None)
    assert cache.get("zero") == 0
    assert cache.get("empty") == ""
    assert cache.get("false") is False
    assert cache.get("none") is None


def test_hashable_keys_of_other_types():
    cache = LRUCache(3)
    cache.put("a", 1)
    cache.put((1, 2), 2)
    cache.put(3.5, 3)
    assert cache.get("a") == 1
    assert cache.get((1, 2)) == 2
    assert cache.get(3.5) == 3


def test_instances_do_not_share_state():
    first = LRUCache(2)
    second = LRUCache(2)
    first.put(1, 100)
    assert second.get(1) == -1


# --- Everything together: random operations against the reference -------------

def test_matches_reference_on_random_operations():
    rng = random.Random(4)
    for trial in range(200):
        capacity = rng.randint(1, 4)
        cache, ref = LRUCache(capacity), Reference(capacity)
        log = []
        for _ in range(60):
            key = rng.randint(0, 6)
            if rng.random() < 0.5:
                value = rng.randint(1, 99)  # never 0: falsy values have their own test
                log.append(f"put({key}, {value})")
                cache.put(key, value)
                ref.put(key, value)
            else:
                log.append(f"get({key})")
                got, expected = cache.get(key), ref.get(key)
                assert got == expected, (
                    f"capacity={capacity}: {'; '.join(log)} -> got {got}, expected {expected}"
                )


# --- Rule 5: O(1) average -------------------------------------------------------
# 300,000 operations on a cache of 100,000 keys. O(1) code finishes in well under
# a second; a list or deque scan per operation (list.remove, index) takes far
# longer than the 5 s limit, because each get here touches the newest key, which
# sits at the far end of an oldest-first list.

def test_large_workload_is_fast():
    n = 100_000
    cache = LRUCache(n)
    # Values are k + 1, never 0, so this test is only about speed.
    for k in range(n):
        cache.put(k, k + 1)
    for k in range(n - 1, -1, -1):
        assert cache.get(k) == k + 1
    for k in range(n, n + n // 2):  # evicts n - 1 down to n // 2
        cache.put(k, k + 1)
    assert cache.get(0) == 1       # 0 was used most recently before the new keys
    assert cache.get(n - 1) == -1  # n - 1 was the least recently used
