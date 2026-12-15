"""Executes every fenced Python example in README.md and docs/*.md.

A block is standalone and always run unless immediately preceded by a
`<!-- doctest: KIND -->` comment:

- `integration`: requires a third-party package that is not a RanCoord
  dependency (OR-Tools, tsplib95, GeoPandas, pandas, scikit-learn,
  NetworkX, ...). Skipped if the package is not installed.
- `network`: performs a real network call. Skipped unless `--run-network`
  is passed (see `tests/conftest.py`).

Each block runs in its own namespace with `rc` already bound to
`rancoord`, matching every doc's stated convention that `rc` is
`import rancoord as rc`.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import rancoord as rc

ROOT = Path(__file__).resolve().parents[2]
DOC_FILES = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]

BLOCK_RE = re.compile(
    r"(?:<!--\s*doctest:\s*(?P<kind>\w+)\s*-->\n+)?```python\n(?P<code>.*?)\n```",
    re.DOTALL,
)


def _collect_blocks() -> list:
    blocks = []
    for path in DOC_FILES:
        text = path.read_text()
        for match in BLOCK_RE.finditer(text):
            kind = match.group("kind")
            line = text.count("\n", 0, match.start()) + 1
            marks = [getattr(pytest.mark, kind)] if kind else []
            blocks.append(
                pytest.param(
                    match.group("code"),
                    kind,
                    id=f"{path.relative_to(ROOT)}:{line}",
                    marks=marks,
                )
            )
    return blocks


@pytest.mark.parametrize(("code", "kind"), _collect_blocks())
def test_doc_example(code: str, kind: str | None, tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    namespace = {"rc": rc}
    try:
        exec(compile(code, "<doc-example>", "exec"), namespace)
    except ImportError as exc:
        if kind == "integration":
            pytest.skip(f"optional third-party package not installed: {exc}")
        raise
