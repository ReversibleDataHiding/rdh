"""Guarantees that every algorithm must meet."""

import numpy as np
import pytest
from covers import COVERS, natural
from hypothesis import given
from hypothesis import strategies as st
from hypothesis.extra.numpy import array_shapes, arrays

import rdh
from rdh.testing import check_method

METHODS = [
    rdh.HistogramShifting(),
    rdh.DifferenceExpansion(),
    rdh.PredictionErrorExpansion(),
    rdh.PixelValueOrdering(),
]

every_method = pytest.mark.parametrize(
    "method", METHODS, ids=lambda method: type(method).__name__
)


@every_method
@pytest.mark.parametrize("cover", COVERS.values(), ids=COVERS.keys())
def test_round_trip_at_every_payload_size(method, cover):
    check_method(method, cover)


@every_method
@given(image=arrays(np.uint8, array_shapes(min_dims=2, max_dims=2, max_side=32)))
def test_round_trip_on_arbitrary_images(method, image):
    check_method(method, image)


@every_method
@given(
    seed=st.integers(0, 2**32 - 1),
    base=st.integers(0, 255),
    levels=st.integers(1, 256),
    skew=st.floats(1, 8),
    shape=st.tuples(st.integers(1, 48), st.integers(1, 48)),
)
def test_round_trip_on_peaked_images(method, seed, base, levels, skew, shape):
    # Peaked histograms, wrapped around the value range, so that most have capacity.
    random = np.random.default_rng(seed).random(shape)
    image = (base + (levels * random**skew).astype(int)) % 256
    check_method(method, image.astype(np.uint8), seed=seed)


@every_method
def test_round_trip_on_every_small_shape(method):
    random = np.random.default_rng(4)
    for rows in range(1, 9):
        for columns in range(1, 9):
            check_method(method, random.integers(98, 101, (rows, columns), np.uint8))


@every_method
def test_marked_image_survives_a_lossless_file(method, tmp_path):
    cover = natural(spread=2)
    rdh.io.write(tmp_path / "marked.png", method.embed(cover, b"hello"))
    marked = rdh.io.read(tmp_path / "marked.png")
    payload, restored = type(method)().extract(marked)
    assert payload == b"hello"
    assert np.array_equal(restored, cover)


@every_method
@given(
    cover=st.sampled_from(["smooth", "smooth dark", "smooth bright", "natural"]),
    changes=st.lists(
        st.tuples(st.integers(0, 199), st.integers(0, 255)), min_size=1, max_size=20
    ),
)
def test_damaged_images_never_cause_other_errors(method, cover, changes):
    # The first 200 pixels hold most of the side information.
    marked = method.embed(COVERS[cover], b"x")
    for position, value in changes:
        marked.flat[position] = value
    try:
        method.extract(marked)
    except rdh.ExtractionError:
        pass


@every_method
@pytest.mark.parametrize("width", [31, 64, 97])
def test_saturation_across_reserved_rows(method, width):
    image = np.full((80, width), 120, dtype=np.uint8)
    image[::2, 1::2] += 1
    image[1:5, ::3] = 255
    image[1:5, 1::3] = 0
    check_method(method, image)
