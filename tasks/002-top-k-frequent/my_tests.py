"""Your tests for task 002: Top k most frequent words

`solution` holds the code from the response being tested. Every test_ function
runs on its own against response A and against response B, with a time limit,
so an infinite loop only fails that one test.

Start with the prompt's own example, then the edge cases the prompt mentions,
then the ones it doesn't.

Every input keeps to the prompt's assumption: 1 <= k <= number of distinct
words. Words are all lowercase, because "alphabetically" doesn't say how case
is handled.
"""

import random
from collections import Counter
from itertools import permutations

from solution import top_k_frequent  # noqa: F401


def reference(words, k):
    """Brute force straight from the prompt: count, sort by (-count, word), take k."""
    counts = Counter(words)
    return sorted(counts, key=lambda w: (-counts[w], w))[:k]


# --- Rule 4, the prompt's own example: equal counts, alphabetical order -------

def test_prompt_tie_example():
    # "apple" and "banana" appear equally often, and banana comes first in the
    # input, so input order can't produce the right answer by luck.
    words = ["banana", "apple", "banana", "apple"]
    assert list(top_k_frequent(words, 2)) == ["apple", "banana"]


# --- Rules 2 and 3: the k most frequent, highest first ------------------------

def test_most_frequent_first():
    words = ["dog", "cat", "bird", "cat", "dog", "cat"]  # cat 3, dog 2, bird 1
    assert list(top_k_frequent(words, 2)) == ["cat", "dog"]


def test_returns_exactly_k():
    words = ["a", "b", "c", "d", "a", "b", "a"]
    for k in range(1, 5):
        assert len(list(top_k_frequent(words, k))) == k


def test_k_is_one():
    words = ["x", "y", "y", "z", "y", "x"]
    assert list(top_k_frequent(words, 1)) == ["y"]


def test_k_equals_number_of_distinct_words():
    # The largest k the prompt allows: every distinct word, fully ordered.
    words = ["c", "a", "b", "c", "b", "c"]  # c 3, b 2, a 1
    assert list(top_k_frequent(words, 3)) == ["c", "b", "a"]


def test_single_word_list():
    assert list(top_k_frequent(["only"], 1)) == ["only"]


def test_each_word_appears_once():
    words = ["a", "a", "a", "b", "b", "c"]
    result = list(top_k_frequent(words, 3))
    assert len(result) == len(set(result))


# --- Rule 4 at the boundary: the tie-break decides who makes the cut ----------

def test_tie_decides_who_makes_the_cut():
    # All counts equal; only the tie-break picks the 2 words that get in.
    # Input is in reverse alphabetical order on purpose.
    words = ["pear", "kiwi", "fig", "apple"]
    assert list(top_k_frequent(words, 2)) == ["apple", "fig"]


def test_tie_at_cutoff_below_a_higher_count():
    # "x" clearly wins first place; b, m and q tie for the one place left.
    words = ["q", "x", "m", "x", "b", "x"]
    assert list(top_k_frequent(words, 2)) == ["x", "b"]


def test_cutoff_tie_ignores_input_order():
    # Same multiset in every order must give the same answer.
    base = ["c", "a", "b", "d", "d"]  # d 2, then a, b, c tie at 1
    for order in permutations(base):
        assert list(top_k_frequent(list(order), 2)) == ["d", "a"], order


def test_prefix_words_tie():
    # "app" sorts before "apple".
    words = ["apple", "app", "apple", "app"]
    assert list(top_k_frequent(words, 2)) == ["app", "apple"]


def test_mixed_counts_and_ties():
    words = ["the", "day", "is", "sunny", "the", "the", "the",
             "sunny", "is", "is", "day", "rain"]
    # the 4, is 3, day 2, sunny 2, rain 1
    assert list(top_k_frequent(words, 4)) == ["the", "is", "day", "sunny"]


# --- Everything together: random inputs against the brute force ---------------

def test_matches_reference_on_random_inputs():
    rng = random.Random(2)
    vocab = ["a", "b", "c", "d", "e", "ab", "ba", "aa"]
    for _ in range(500):
        words = [rng.choice(vocab) for _ in range(rng.randint(1, 30))]
        k = rng.randint(1, len(set(words)))
        expected = reference(words, k)
        got = list(top_k_frequent(list(words), k))
        assert got == expected, f"words={words} k={k} got={got} expected={expected}"


# --- Rule 5: a large input finishes well inside the 5 s limit -----------------
# Python can't reliably tell O(n log k) from O(n log n) by timing, so this only
# catches something much slower, such as words.count() inside a loop.

def test_large_input_finishes():
    rng = random.Random(5)
    words = []
    for i in range(20_000):
        words += [f"w{i:05d}"] * (i % 19 + 1)  # about 200,000 words
    rng.shuffle(words)
    assert list(top_k_frequent(words, 10)) == reference(words, 10)


# --- Not a rule: side effect on the caller's list -----------------------------
# The prompt doesn't forbid changing `words`. A failure here is a code quality
# issue, not an instructions issue.

def test_does_not_modify_input():
    words = ["b", "a", "b", "c", "a", "b"]
    before = list(words)
    top_k_frequent(words, 2)
    assert words == before
