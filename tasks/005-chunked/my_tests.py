"""Your tests for task 005: Lazy chunking generator

`solution` holds the code from the response being tested. Every test_ function
runs on its own against response A and against response B, with a time limit,
so an infinite loop only fails that one test.

Start with the prompt's own example, then the edge cases the prompt mentions,
then the ones it doesn't.

Rules from the prompt:
  1. chunked(iterable, n) is a generator function yielding lists of n
     consecutive items, from any iterable.
  2. The last list may be shorter than n.
  3. Lazy: works on very large or infinite iterators and only pulls items as
     they are needed.
  4. ValueError if n < 1.
  5. The answer shows an example.
  6. It explains why the solution is lazy.

A generator function's body only runs on the first next(), so the ValueError
tests iterate before expecting it.
"""

from solution import chunked  # noqa: F401


class Endless:
    """Acts like itertools.count(), but fails the test once more than `limit`
    items are pulled. A non-lazy answer that calls list() on a real count()
    never returns and eats memory until the machine kills it; this stops it in
    a fraction of a second with a clear message instead."""

    def __init__(self, limit=10_000):
        self.limit = limit
        self.pulled = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self.pulled >= self.limit:
            raise AssertionError(f"pulled over {self.limit} items from an endless input: not lazy")
        self.pulled += 1
        return self.pulled - 1


class Counting:
    """An iterator over `source` that records how many items were pulled."""

    def __init__(self, source):
        self.it = iter(source)
        self.pulled = 0

    def __iter__(self):
        return self

    def __next__(self):
        item = next(self.it)
        self.pulled += 1
        return item


# --- Rules 1 and 2: the chunks themselves ------------------------------------

def test_even_split():
    assert list(chunked([1, 2, 3, 4, 5, 6], 2)) == [[1, 2], [3, 4], [5, 6]]


def test_last_chunk_shorter():
    assert list(chunked([1, 2, 3, 4, 5], 2)) == [[1, 2], [3, 4], [5]]


def test_no_empty_trailing_chunk():
    # Length divisible by n: the last chunk is full, with no [] after it.
    assert list(chunked(range(6), 3)) == [[0, 1, 2], [3, 4, 5]]


def test_empty_iterable_yields_nothing():
    assert list(chunked([], 3)) == []
    assert list(chunked(iter([]), 3)) == []


def test_n_is_one():
    assert list(chunked("abc", 1)) == [["a"], ["b"], ["c"]]


def test_n_larger_than_input():
    assert list(chunked([1, 2], 5)) == [[1, 2]]


def test_chunks_are_lists():
    for chunk in chunked((1, 2, 3), 2):
        assert type(chunk) is list, f"got {type(chunk).__name__}"


def test_chunks_are_separate_lists():
    # Reusing and clearing one buffer list would make collected chunks change.
    chunks = list(chunked(range(6), 2))
    assert chunks == [[0, 1], [2, 3], [4, 5]]
    assert chunks[0] is not chunks[1]


def test_falsy_items_kept():
    assert list(chunked([0, None, "", False, 0], 2)) == [[0, None], ["", False], [0]]


# --- "any iterable" ------------------------------------------------------------

def test_works_on_a_generator():
    gen = (x * x for x in range(5))
    assert list(chunked(gen, 2)) == [[0, 1], [4, 9], [16]]


def test_works_on_a_string_tuple_and_range():
    assert list(chunked("abcde", 2)) == [["a", "b"], ["c", "d"], ["e"]]
    assert list(chunked((1, 2, 3), 3)) == [[1, 2, 3]]
    assert list(chunked(range(1, 4), 2)) == [[1, 2], [3]]


def test_works_on_a_dict_and_set():
    assert list(chunked({"a": 1, "b": 2, "c": 3}, 2)) == [["a", "b"], ["c"]]
    assert sorted(x for chunk in chunked({5, 6, 7}, 2) for x in chunk) == [5, 6, 7]


# --- Rule 3: laziness ------------------------------------------------------------

def test_infinite_iterator():
    gen = chunked(Endless(), 3)
    assert next(gen) == [0, 1, 2]
    assert next(gen) == [3, 4, 5]


def test_returns_an_iterator_and_pulls_nothing_up_front():
    source = Counting(range(100))
    gen = chunked(source, 3)
    assert iter(gen) is gen, "chunked(...) should return an iterator"
    assert source.pulled == 0


def test_first_chunk_pulls_only_n_items():
    # "Only pull items as they are needed": the first chunk needs exactly 3.
    source = Counting(range(100))
    gen = chunked(source, 3)
    next(gen)
    assert source.pulled == 3, f"pulled {source.pulled} items for one chunk of 3"


def test_leftover_items_stay_in_the_source():
    it = iter(range(10))
    gen = chunked(it, 3)
    next(gen)
    assert next(it) == 3


# --- Rule 4: ValueError for n < 1 ------------------------------------------------

def test_zero_raises_value_error():
    try:
        list(chunked([1, 2, 3], 0))
    except ValueError:
        return
    raise AssertionError("n=0 did not raise ValueError")


def test_negative_raises_value_error():
    try:
        list(chunked([1, 2, 3], -2))
    except ValueError:
        return
    raise AssertionError("n=-2 did not raise ValueError")


def test_zero_with_infinite_input_raises():
    # The check must not depend on the input running out.
    try:
        next(iter(chunked(Endless(), 0)))
    except ValueError:
        return
    raise AssertionError("n=0 did not raise ValueError")


def test_zero_with_empty_input_raises():
    try:
        list(chunked([], 0))
    except ValueError:
        return
    raise AssertionError("n=0 on empty input did not raise ValueError")
