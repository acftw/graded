The robust approach is to resolve the final path and confirm it still lies inside the base directory:

```python
from pathlib import Path


def read_user_file(base_dir, filename):
    base = Path(base_dir).resolve()
    target = (base / filename).resolve()
    if not str(target).startswith(str(base)):
        raise PermissionError("path escapes base directory")
    return target.read_text(encoding="utf-8")
```

**Why this is safe**

- `resolve()` turns the path into an absolute path, collapsing every `..` and following symbolic links, so the check runs on where the file really is.
- If the user passes an absolute path such as `/etc/passwd`, `base / filename` becomes that absolute path, it does not start with the base directory, and the function refuses it.
- Any resolved path that does not start with the base directory is outside it, so the check catches every escape.
