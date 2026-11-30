"""Tests for the example challenge."""

from solution import sum_numbers


def test_mixed():
    assert sum_numbers([1, 2.5, "3", None]) == 3.5


def test_booleans_ignored():
    assert sum_numbers([True, False, 10]) == 10


def test_no_numbers():
    assert sum_numbers(["a", None]) == 0
