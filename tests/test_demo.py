"""The Python side of the browser demo."""

import io
import runpy
from pathlib import Path

import numpy as np
import pytest
from covers import natural
from PIL import Image

PATH = Path(__file__).parent.parent / "docs" / "demo" / "demo.py"
pytestmark = pytest.mark.skipif(not PATH.exists(), reason="needs the repository")
COVER = natural(spread=3)


def encoded(image, kind="PNG"):
    buffer = io.BytesIO()
    image.save(buffer, format=kind)
    return buffer.getvalue()


@pytest.fixture
def call(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return runpy.run_path(str(PATH))["call"]


@pytest.mark.parametrize(
    "method",
    [
        "PredictionErrorExpansion",
        "PixelValueOrdering",
        "DifferenceExpansion",
        "HistogramShifting",
    ],
)
def test_hide_and_reveal(call, method):
    loaded = call("load", encoded(Image.fromarray(COVER)))["value"]
    assert loaded["pixels"] == COVER.tobytes() and loaded["changes"] == []
    hidden = call("hide", method, "Grüße", 0)["value"]
    assert hidden["different"] == 0 and hidden["payloadMatches"]
    assert hidden["bits"] == 8 * len("Grüße".encode())
    revealed = call("reveal", method, hidden["png"])["value"]
    assert revealed["message"] == "Grüße"
    assert revealed["restored"]["pixels"] == COVER.tobytes()

    filled = call("hide", method, None, 1.0)["value"]
    assert filled["bits"] == call("capacity", method)["value"] // 8 * 8
    assert filled["different"] == 0


def test_other_images_are_converted(call):
    wide = Image.new("RGBA", (2048, 512), (255, 0, 0, 0))
    loaded = call("load", encoded(wide))["value"]
    assert (loaded["width"], loaded["height"]) == (1024, 256)
    assert set(loaded["pixels"]) == {255}  # transparent becomes white
    assert len(loaded["changes"]) == 2
    photo = Image.fromarray(np.dstack([COVER] * 3))
    assert call("load", encoded(photo, "JPEG"))["value"]["changes"]


def test_problems_are_explained(call):
    for name, *method in [("load",), ("reveal", "DifferenceExpansion")]:
        problem = call(name, *method, b"not an image")["problem"]
        assert "not a readable image" in problem
    call("load", encoded(Image.new("L", (64, 64), 255)))
    assert "does not fit" in call("hide", "PixelValueOrdering", "hello", 0)["problem"]
    unmarked = encoded(Image.fromarray(COVER))
    assert (
        "No readable payload"
        in call("reveal", "DifferenceExpansion", unmarked)["problem"]
    )
    jpeg = encoded(Image.fromarray(COVER), "JPEG")
    assert "cannot be used" in call("reveal", "DifferenceExpansion", jpeg)["problem"]
