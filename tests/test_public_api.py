"""Calls that users may rely on. Adding optional parameters is allowed."""

from inspect import signature

import pytest

import rdh
from rdh import testing

METHODS = [
    rdh.HistogramShifting,
    rdh.DifferenceExpansion,
    rdh.PredictionErrorExpansion,
    rdh.PixelValueOrdering,
]


def assert_accepts(function, *names):
    """Check that the named arguments work both by position and by keyword."""
    expected = {name: name for name in names}
    assert signature(function).bind(*names).arguments == expected
    signature(function).bind(**expected)


def test_exported_names_exist():
    assert {"ReversibleMethod", "__version__", "io", "metrics"} <= set(rdh.__all__)
    assert {cls.__name__ for cls in METHODS} <= set(rdh.__all__)
    assert all(hasattr(rdh, name) for name in rdh.__all__)


@pytest.mark.parametrize("cls", METHODS)
def test_method_signatures(cls):
    assert issubclass(cls, rdh.ReversibleMethod)
    method = cls()
    assert_accepts(method.capacity, "cover")
    assert_accepts(method.embed, "cover", "payload")
    assert_accepts(method.extract, "marked")


@pytest.mark.parametrize(
    ("function", "names"),
    [
        (rdh.PixelValueOrdering, ["block"]),
        (rdh.io.read, ["path"]),
        (rdh.io.write, ["path", "image"]),
        (rdh.metrics.psnr, ["cover", "marked"]),
        (rdh.metrics.ssim, ["cover", "marked"]),
        (rdh.metrics.bits_per_pixel, ["bits", "image"]),
        (testing.check_round_trip, ["method", "cover", "payload"]),
        (testing.check_method, ["method", "cover"]),
    ],
)
def test_function_signatures(function, names):
    assert_accepts(function, *names)


def test_check_method_accepts_a_seed():
    signature(testing.check_method).bind("method", "cover", seed=1)


@pytest.mark.parametrize("name", ["CapacityError", "ExtractionError"])
def test_errors_can_be_caught_broadly(name):
    assert {name, "RDHError"} <= set(rdh.__all__)
    assert issubclass(getattr(rdh, name), rdh.RDHError)
    assert issubclass(getattr(rdh, name), ValueError)


def test_invalid_images_raise_public_errors(tmp_path):
    import numpy as np

    for invalid, error in [(None, TypeError), (np.zeros((1, 0), np.uint8), ValueError)]:
        with pytest.raises(error):
            rdh.metrics.bits_per_pixel(8, invalid)
        with pytest.raises(error):
            rdh.io.write(tmp_path / "bad.png", invalid)
    assert not (tmp_path / "bad.png").exists()
