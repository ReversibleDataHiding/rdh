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


@pytest.mark.skipif(not (ROOT / "docs/papers.json").exists(), reason="needs the site")
def test_bibliography_links_to_existing_methods():
    import json

    entries = json.loads((ROOT / "docs/papers.json").read_text("utf-8"))
    assert len({p["doi"].lower() for p in entries}) == len(entries)
    for paper in entries:
        assert paper["authors"] and paper["title"] and paper["year"]
        assert re.fullmatch(r"10\.[0-9]+/[-.a-zA-Z0-9_]+", paper["doi"])
        if slug := paper.get("implementation"):
            assert (ROOT / f"docs/algorithms/{slug}.md").is_file()
            module = slug.replace("-", "_")
            assert (ROOT / f"src/rdh/methods/_{module}.py").is_file()
