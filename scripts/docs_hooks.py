"""MkDocs hook: put a wheel of this library next to the browser demo."""

import subprocess
import sys
import tempfile
from pathlib import Path


def on_post_build(config, **kwargs) -> None:
    root = Path(config["config_file_path"]).parent
    target = Path(config["site_dir"]) / "demo" / "rdh.whl"
    with tempfile.TemporaryDirectory() as folder:
        command = [sys.executable, "-m", "hatchling", "build", "-t", "wheel"]
        subprocess.run([*command, "-d", folder], cwd=root, check=True)
        (wheel,) = Path(folder).glob("*.whl")
        target.write_bytes(wheel.read_bytes())
