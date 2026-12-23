import sys
from math import inf

import numpy as np
import pytest
from covers import natural

import rdh
from rdh import metrics

COVER = natural()


def test_psnr_of_identical_images_is_infinite():
    assert metrics.psnr(COVER, COVER.copy()) == inf


def test_psnr_known_values():
    zeros = np.zeros((10, 10), np.uint8)
    assert metrics.psnr(zeros, zeros + np.uint8(1)) == pytest.approx(48.1308, abs=1e-4)
    # The largest possible error must not wrap around, in either order.
    white = np.full((10, 10), 255, np.uint8)
    assert metrics.psnr(zeros, white) == metrics.psnr(white, zeros) == 0
    one_pixel = zeros.copy()
    one_pixel[0, 0] = 1
    assert metrics.psnr(zeros, one_pixel) == pytest.approx(68.1308, abs=1e-4)


def reference_ssim(x, y):
    """SSIM written directly from the paper, without scikit-image."""
    axis = np.arange(-5, 6)
    window = np.exp(-(axis**2) / (2 * 1.5**2))
    window = np.outer(window, window) / window.sum() ** 2
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    x, y = x.astype(float), y.astype(float)

    def mean(image):
        patches = np.lib.stride_tricks.sliding_window_view(image, (11, 11))
        return np.einsum("ijkl,kl->ij", patches, window)

    mx, my = mean(x), mean(y)
    vx, vy, cov = mean(x * x) - mx**2, mean(y * y) - my**2, mean(x * y) - mx * my
    value = (2 * mx * my + c1) * (2 * cov + c2)
    return np.mean(value / ((mx**2 + my**2 + c1) * (vx + vy + c2)))


def test_ssim_matches_the_paper():
    pytest.importorskip("skimage")
    marked = rdh.PredictionErrorExpansion().embed(COVER, b"\xa5" * 400)
    noisy = np.random.default_rng(0).integers(0, 256, COVER.shape, np.uint8)
    for other in (marked, noisy):
        expected = reference_ssim(COVER, other)
        assert metrics.ssim(COVER, other) == pytest.approx(expected, abs=1e-6)
    assert metrics.ssim(COVER, COVER) == pytest.approx(1)


def test_ssim_without_scikit_image_says_what_to_install(monkeypatch):
    monkeypatch.setitem(sys.modules, "skimage.metrics", None)
    with pytest.raises(ImportError, match=r"pip install rdh\[ssim\]"):
        metrics.ssim(COVER, COVER)


def test_ssim_rejects_tiny_images():
    tiny = np.zeros((10, 40), np.uint8)
    with pytest.raises(ValueError, match="11 by 11"):
        metrics.ssim(tiny, tiny)


def test_bits_per_pixel():
    assert metrics.bits_per_pixel(50, np.zeros((10, 10), np.uint8)) == 0.5


@pytest.mark.parametrize("measure", [metrics.psnr, metrics.ssim])
def test_invalid_pairs(measure):
    with pytest.raises(ValueError, match="differ in shape"):
        measure(COVER, COVER[1:])
    with pytest.raises(TypeError):
        measure(COVER, COVER.astype(float))
    with pytest.raises(ValueError, match="2-D"):
        measure(COVER[None], COVER[None])
