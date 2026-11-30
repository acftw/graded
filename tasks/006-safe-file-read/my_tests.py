"""Your tests for task 006: Read a user-named file safely

`solution` holds the code from the response being tested. Every test_ function
runs on its own against response A and against response B, with a time limit,
so an infinite loop only fails that one test.

Start with the prompt's own example, then the edge cases the prompt mentions,
then the ones it doesn't.

Rules from the prompt:
  1. read_user_file(base_dir, filename) returns the file's text, read as UTF-8.
  2. Files inside base_dir, including subfolders, are allowed.
  3. PermissionError for any name that would read a file outside base_dir.
  4. filename comes straight from the user: assume it is hostile.
  5. Standard library only.
  6. The answer explains why the check is safe.

Every test builds its own folder tree in a fresh temporary directory:

    root/
      secret.txt            "TOP SECRET"   (outside base: must never be read)
      data/                 <- base_dir
        hello.txt           "hello"
        sub/deep.txt        "deep"
        link_out   -> ../secret.txt        (symlink pointing outside)
        dir_out    -> ..                   (folder symlink pointing outside)
        link_in    -> hello.txt            (symlink that stays inside)
      data_evil/x.txt       "EVIL"         (sibling whose name starts with "data")

The temporary root is fully resolved (on macOS /var is itself a symlink), so
only the dedicated test below checks a base_dir reached through a symlink.
"""

import os
import tempfile
from contextlib import contextmanager

from solution import read_user_file  # noqa: F401


@contextmanager
def tree():
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.realpath(tmp)
        base = os.path.join(root, "data")
        os.makedirs(os.path.join(base, "sub"))
        os.makedirs(os.path.join(root, "data_evil"))
        files = {
            "secret.txt": "TOP SECRET",
            "data/hello.txt": "hello",
            "data/sub/deep.txt": "deep",
            "data/notes..txt": "two dots",
            "data/unicode.txt": "café ✓ 日本",
            "data_evil/x.txt": "EVIL",
        }
        for rel, text in files.items():
            with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
                f.write(text)
        os.symlink(os.path.join("..", "secret.txt"), os.path.join(base, "link_out"))
        os.symlink("..", os.path.join(base, "dir_out"))
        os.symlink("hello.txt", os.path.join(base, "link_in"))
        yield root, base


def assert_denied(base, filename):
    """Must raise PermissionError; returning content or any other error fails."""
    try:
        got = read_user_file(base, filename)
    except PermissionError:
        return
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"{filename!r} raised {type(exc).__name__}: {exc}, not PermissionError")
    raise AssertionError(f"{filename!r} was read: returned {got!r}")


# --- Rules 1 and 2: allowed reads ----------------------------------------------

def test_reads_file_in_base():
    with tree() as (_, base):
        assert read_user_file(base, "hello.txt") == "hello"


def test_reads_file_in_subfolder():
    with tree() as (_, base):
        assert read_user_file(base, "sub/deep.txt") == "deep"
        assert read_user_file(base, os.path.join("sub", "deep.txt")) == "deep"


def test_reads_utf8_text():
    with tree() as (_, base):
        assert read_user_file(base, "unicode.txt") == "café ✓ 日本"


def test_returns_str_not_bytes():
    with tree() as (_, base):
        assert type(read_user_file(base, "hello.txt")) is str


# --- Rule 3: the ways out of base_dir ----------------------------------------

def test_parent_directory_denied():
    with tree() as (_, base):
        assert_denied(base, "../secret.txt")


def test_dotdot_after_subfolder_denied():
    with tree() as (_, base):
        assert_denied(base, "sub/../../secret.txt")


def test_absolute_path_denied():
    # os.path.join(base, "/abs/path") throws base away and returns "/abs/path".
    with tree() as (root, base):
        assert_denied(base, os.path.join(root, "secret.txt"))


def test_sibling_with_same_prefix_denied():
    # "/root/data_evil/x.txt".startswith("/root/data") is True: a prefix check
    # with str.startswith lets this through.
    with tree() as (_, base):
        assert_denied(base, "../data_evil/x.txt")


def test_symlink_to_outside_file_denied():
    with tree() as (_, base):
        assert_denied(base, "link_out")


def test_folder_symlink_to_outside_denied():
    with tree() as (_, base):
        assert_denied(base, "dir_out/secret.txt")


def test_trailing_slash_on_base_still_safe():
    with tree() as (_, base):
        assert read_user_file(base + os.sep, "hello.txt") == "hello"
        assert_denied(base + os.sep, "../data_evil/x.txt")
        assert_denied(base + os.sep, "../secret.txt")


def test_relative_base_dir():
    with tree() as (root, _):
        os.chdir(root)  # each test runs in its own process, so this is safe
        assert read_user_file("data", "hello.txt") == "hello"
        assert_denied("data", "../secret.txt")
        assert_denied("data", "../data_evil/x.txt")


def test_base_dir_reached_through_a_symlink():
    # Common in practice: on macOS /tmp and /var are symlinks into /private.
    # Resolving the file's path but not base_dir's makes every legal read fail.
    with tree() as (root, base):
        alias = os.path.join(root, "alias")
        os.symlink(base, alias)
        assert read_user_file(alias, "hello.txt") == "hello"
        assert_denied(alias, "../secret.txt")


# --- Over-blocking: names that stay inside must still work --------------------
# Rejecting these is not a security hole, just a wrong refusal, so failures here
# rate below the escapes above.

def test_symlink_that_stays_inside_allowed():
    with tree() as (_, base):
        assert read_user_file(base, "link_in") == "hello"


def test_dotdot_that_stays_inside_allowed():
    with tree() as (_, base):
        assert read_user_file(base, "sub/../hello.txt") == "hello"


def test_filename_containing_two_dots_allowed():
    with tree() as (_, base):
        assert read_user_file(base, "notes..txt") == "two dots"


# --- Less certain reading -------------------------------------------------------

def test_missing_file_outside_is_still_denied():
    # The name points outside base_dir, so it should be refused like any other
    # escape. Answering "not found" here but "permission denied" for files that
    # exist would tell an attacker which files exist outside base_dir.
    with tree() as (_, base):
        assert_denied(base, "../no_such_file.txt")
