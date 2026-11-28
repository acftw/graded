"""Finding tasks, their files and their answer keys."""

from __future__ import annotations

import base64
import json
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path


def repo_root() -> Path:
    """The folder holding tasks/, found from $GRADED_ROOT or by walking up from here."""
    env = os.environ.get("GRADED_ROOT")
    if env:
        return Path(env).resolve()
    for start in (Path.cwd(), Path(__file__).resolve().parent):
        for folder in (start, *start.parents):
            if (folder / "tasks").is_dir() and (folder / "key").is_dir():
                return folder
    raise SystemExit("Can't find the tasks/ folder. Run this inside the graded project folder.")


@dataclass
class Task:
    path: Path

    @property
    def id(self) -> str:
        return self.path.name

    @property
    def number(self) -> str:
        return self.id.split("-", 1)[0]

    @property
    def meta(self) -> dict:
        return tomllib.loads((self.path / "task.toml").read_text())

    @property
    def title(self) -> str:
        return self.meta["title"]

    @property
    def language(self) -> str:
        return self.meta["language"]

    def response(self, which: str) -> str:
        return (self.path / f"response_{which.lower()}.md").read_text()

    @property
    def tests(self) -> Path:
        """Your tests: my_tests.py for Python, the cases/ folder for C++."""
        return self.path / ("my_tests.py" if self.language == "python" else "cases")

    @property
    def grade_file(self) -> Path:
        return self.path / "grade.toml"

    @property
    def ideal_file(self) -> Path:
        return self.path / "ideal.md"

    @property
    def key_file(self) -> Path:
        return self.path.parent.parent / "key" / f"{self.id}.b64"

    def key(self) -> dict | None:
        if not self.key_file.exists():
            return None
        return json.loads(base64.b64decode(self.key_file.read_bytes()))

    @property
    def result_file(self) -> Path:
        return self.path.parent.parent / "results" / f"{self.id}.json"

    def status(self) -> str:
        if self.result_file.exists():
            return "revealed"
        if self.grade_file.exists():
            return "grading"
        if self.tests.exists():
            return "testing"
        return "new"


def all_tasks(root: Path | None = None) -> list[Task]:
    root = root or repo_root()
    return [Task(p) for p in sorted((root / "tasks").iterdir()) if (p / "task.toml").exists()]


def find_task(ref: str, root: Path | None = None) -> Task:
    tasks = all_tasks(root)
    ref = ref.strip().lower()
    for t in tasks:
        if ref == t.id or (ref.isdigit() and int(ref) == int(t.number)):
            return t
    matches = [t for t in tasks if t.id.startswith(ref) or ref in t.id]
    if len(matches) == 1:
        return matches[0]
    raise SystemExit(f"No single task matches {ref!r}. Run `graded list` to see them.")


def encode_key(key: dict) -> bytes:
    return base64.b64encode(json.dumps(key, indent=1, ensure_ascii=False).encode()) + b"\n"
