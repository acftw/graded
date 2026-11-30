"""Your tests for task 003: Parse a duration string

`solution` holds the code from the response being tested. Every test_ function
runs on its own against response A and against response B, with a time limit,
so an infinite loop only fails that one test.

Start with the prompt's own example, then the edge cases the prompt mentions,
then the ones it doesn't.

Rules from the prompt:
  1. parse_duration(text) returns the total seconds as an int.
  2. Units are h, m and s, in that order, each at most once.
  3. Each unit directly follows a non-negative integer.
  4. At least one unit is required.
  5. No spaces.
  6. ValueError for anything else: empty string, unknown unit, number with no
     unit, units out of order.
  7. The explanation says how invalid input is rejected.

Left untested because the prompt doesn't settle them: leading zeros ("01h").
"""

from solution import parse_duration  # noqa: F401


def assert_rejects(text):
    """The call must raise ValueError; any other result or exception fails."""
    try:
        got = parse_duration(text)
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"{text!r} raised {type(exc).__name__}, not ValueError")
    raise AssertionError(f"{text!r} returned {got!r}, expected ValueError")


# --- Valid input -------------------------------------------------------------

def test_prompt_examples():
    assert parse_duration("1h30m") == 5400
    assert parse_duration("45s") == 45
    assert parse_duration("2h5s") == 7205


def test_each_unit_alone():
    assert parse_duration("2h") == 7200
    assert parse_duration("3m") == 180
    assert parse_duration("9s") == 9


def test_all_three_units():
    assert parse_duration("1h2m3s") == 3723


def test_minutes_and_seconds_without_hours():
    assert parse_duration("2m30s") == 150


def test_zero_is_a_non_negative_integer():
    assert parse_duration("0s") == 0
    assert parse_duration("0h0m0s") == 0
    assert parse_duration("0h5s") == 5


def test_values_are_not_capped():
    # Nothing in the prompt limits minutes or seconds to 59.
    assert parse_duration("90m") == 5400
    assert parse_duration("1h75s") == 3675
    assert parse_duration("100h") == 360000


def test_multi_digit_numbers():
    assert parse_duration("12h34m56s") == 12 * 3600 + 34 * 60 + 56


def test_returns_an_int():
    result = parse_duration("1h30m")
    assert type(result) is int, f"returned {type(result).__name__}"


# --- Rule 6, the cases the prompt names --------------------------------------

def test_empty_string_rejected():
    assert_rejects("")


def test_unknown_units_rejected():
    for text in ["5d", "5x", "1h5d", "1H", "30S"]:
        assert_rejects(text)


def test_number_without_unit_rejected():
    for text in ["5", "1h30", "1h2m3"]:
        assert_rejects(text)


def test_units_out_of_order_rejected():
    for text in ["30m1h", "5s1m", "1s2h", "1h5s2m"]:
        assert_rejects(text)


# --- Rules 2 to 5 -------------------------------------------------------------

def test_repeated_unit_rejected():
    for text in ["1h1h", "1m2m", "1s1s", "1h2m3m"]:
        assert_rejects(text)


def test_unit_without_number_rejected():
    for text in ["h", "m", "s", "hms", "1hm", "m30s"]:
        assert_rejects(text)


def test_spaces_rejected():
    for text in ["1h 30m", " 1h", "1h ", "1 h", " "]:
        assert_rejects(text)


def test_trailing_newline_rejected():
    # A regex checked with re.match(...$) accepts "1h\n", because $ also matches
    # just before a final newline. "Anything else" must raise.
    assert_rejects("1h\n")
    assert_rejects("30m\n")


def test_other_whitespace_rejected():
    for text in ["\t1h", "1h\t", "1h\n30m"]:
        assert_rejects(text)


def test_negative_numbers_rejected():
    for text in ["-5s", "1h-5m", "-1h30m"]:
        assert_rejects(text)


def test_decimals_rejected():
    for text in ["1.5h", "0.5s"]:
        assert_rejects(text)


def test_junk_around_valid_text_rejected():
    for text in ["1h30mx", "x1h", "1h30m!", "abc"]:
        assert_rejects(text)


# --- Things int() accepts that aren't plain non-negative integers -------------
# Failures here are realistic but less certain readings of the prompt, so they
# rate below the cases above.

def test_plus_sign_rejected():
    assert_rejects("+5s")


def test_underscore_digits_rejected():
    # int("1_000") is 1000, but "1_000" isn't how anyone writes a duration.
    assert_rejects("1_000s")


def test_non_ascii_digits_rejected():
    # \d and int() both accept Arabic-Indic and full-width digits.
    assert_rejects("٥s")   # Arabic-Indic five
    assert_rejects("５m")   # full-width five
