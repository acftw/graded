Write a Python generator function `chunked(iterable, n)` that yields lists of `n` consecutive items from any iterable. The last list may be shorter than `n`.

Requirements:

- It must be lazy: it has to work on very large or infinite iterators and only pull items as they are needed.
- Raise `ValueError` if `n` is less than 1.

Show an example and explain why your solution is lazy.
