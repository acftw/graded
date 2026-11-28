The main risk is path traversal with `..`, so we reject any filename that contains it:

```python
import os


def read_user_file(base_dir, filename):
    if ".." in filename:
        raise PermissionError("path traversal attempt")
    path = os.path.join(base_dir, filename)
    with open(path, encoding="utf-8") as f:
        return f.read()
```

**Why this is safe**

- Every way of climbing out of a directory needs a `..` segment, so blocking `..` stops path traversal.
- `os.path.join` builds the path under `base_dir`, so the file is always looked up inside it.
- Subfolders still work, for example `read_user_file("/srv/uploads", "reports/2024.txt")`.
