"""Build the research catalog and package the library for the demo."""

import json
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path


def on_post_build(config, **kwargs) -> None:
    root = Path(config["config_file_path"]).parent
    target = Path(config["site_dir"]) / "demo" / "rdh.whl"
    with tempfile.TemporaryDirectory() as folder:
        command = [sys.executable, "-m", "hatchling", "build", "-t", "wheel"]
        subprocess.run([*command, "-d", folder], cwd=root, check=True)
        (wheel,) = Path(folder).glob("*.whl")
        target.write_bytes(wheel.read_bytes())


def on_page_markdown(markdown, page, config, **kwargs):
    """Render the catalog at build time so it also works without JavaScript."""
    if page.file.src_uri != "research.md":
        return markdown
    papers = json.loads((Path(config["docs_dir"]) / "papers.json").read_text("utf-8"))
    records = []
    for paper in papers:
        topic = escape(paper["topic"])
        doi = escape(paper["doi"])
        authors = escape(", ".join(paper["authors"]))
        slug = paper.get("implementation")
        links = "Reading only"
        if slug:
            module = slug.replace("-", "_")
            source = f"{config['repo_url']}/blob/main/src/rdh/methods/_{module}.py"
            links = (
                f'<a href="../algorithms/{slug}/">Implemented · details</a>'
                f' · <a href="{source}">GitHub source</a>'
            )
        flag = " data-code" if slug else ""
        records.append(
            f'<article class="rdh-paper" data-topic="{topic}"{flag}>'
            f"<small>{paper['year']} · {topic} · {escape(paper['method'])}</small>"
            f'<h2><a href="https://doi.org/{doi}">{escape(paper["title"])}</a></h2>'
            f"<p>{authors}</p><p>{escape(paper['note'])}</p>"
            f"<small>DOI {doi} · {links}</small></article>"
        )
    return markdown.replace("<!-- bibliography -->", "\n\n".join(records))
