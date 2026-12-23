import numpy as np
import pytest
from PIL import Image

import rdh


@pytest.mark.parametrize("suffix", [".png", ".tif", ".tiff", ".bmp", ".PNG"])
def test_write_then_read_is_exact(tmp_path, suffix):
    image = np.arange(256, dtype=np.uint8).repeat(3).reshape(24, 32)
    path = tmp_path / f"image{suffix}"
    rdh.io.write(path, image)
    assert np.array_equal(rdh.io.read(path), image)


def test_write_rejects_lossy_format(tmp_path):
    with pytest.raises(ValueError, match="unsupported extension"):
        rdh.io.write(tmp_path / "image.jpg", np.zeros((8, 8), dtype=np.uint8))


@pytest.mark.parametrize("bad", [np.zeros((8, 8)), np.zeros((8, 8, 3), np.uint8)])
def test_write_rejects_other_arrays(tmp_path, bad):
    with pytest.raises(ValueError, match="2-D uint8"):
        rdh.io.write(tmp_path / "image.png", bad)


@pytest.mark.parametrize("mode", ["RGB", "LA", "P", "1", "I;16"])
def test_read_rejects_other_modes(tmp_path, mode):
    path = tmp_path / "image.png"
    Image.new(mode, (8, 8)).save(path)
    with pytest.raises(ValueError, match="not an 8-bit grayscale"):
        rdh.io.read(path)


def test_read_rejects_jpeg_even_when_renamed(tmp_path):
    path = tmp_path / "image.png"
    Image.new("L", (8, 8)).save(path, format="JPEG")
    with pytest.raises(OSError):
        rdh.io.read(path)
