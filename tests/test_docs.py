"""The Python examples in the documentation must run."""

import re
from pathlib import Path

import pytest
from covers import natural

import rdh

ROOT = Path(__file__).parent.parent
PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]


def examples(page):
    return re.findall(r"^```python\n(.*?)^```", page.read_text("utf-8"), re.M | re.S)


@pytest.mark.parametrize(
    "page",
    [page for page in PAGES if page.exists() and examples(page)],
    ids=lambda page: page.name,
)
def test_examples_run(page, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    rdh.io.write("cover.png", natural(spread=3))
    exec("\n".join(examples(page)), {})
