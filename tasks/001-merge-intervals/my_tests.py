"""Your tests for task 001: Merge overlapping intervals

`solution` holds the code from the response being tested. Every test_ function
runs on its own against response A and against response B, with a time limit,
so an infinite loop only fails that one test.

Start with the prompt's own example, then the edge cases the prompt mentions,
then the ones it doesn't.
"""

from solution import merge_intervals  # noqa: F401

def test_prompt_example():
    assert merge_intervals([[1, 3], [2, 6]]) == [[1, 6]]
