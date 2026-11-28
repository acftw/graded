Write a Python function `read_user_file(base_dir, filename)` for a web application. It returns the text content (UTF-8) of the file `filename` inside the directory `base_dir`.

`filename` comes straight from the user, so the function must raise `PermissionError` for any name that would read a file outside `base_dir`. Files in subfolders of `base_dir` are allowed.

Use only the standard library, and explain why your check is safe.
