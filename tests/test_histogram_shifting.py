import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from hypothesis.extra.numpy import array_shapes, arrays

import rdh
from rdh.testing import check_method, check_round_trip

METHOD = rdh.HistogramShifting()


def natural(low=0, high=255, center=120, spread=12, shape=(96, 128), seed=1):
    """A noisy gradient, clipped to a range: a bell-shaped histogram."""
    noise = np.random.default_rng(seed).normal(center, spread, shape)
    slope = np.linspace(-20, 20, shape[1])
    return np.clip(noise + slope, low, high).astype(np.uint8)


def every_value_used(peak):
    """No value is unused, so pixels at the minimum have to be recorded."""
    values = np.concatenate([np.arange(256).repeat(3), np.full(3000, peak)])
    values = np.random.default_rng(2).permutation(values.astype(np.uint8))
    return values.reshape(24, -1)


def rarest_next_to_peak(peak, rarest):
    """The rarest value adjoins the peak, where it would be ambiguous to use."""
    counts = np.full(256, 5)
    counts[peak], counts[rarest] = 3000, 1
    values = np.random.default_rng(3).permutation(np.arange(256).repeat(counts))
    values = np.concatenate([np.full(16, peak), values])  # keep it out of the header
    return values.astype(np.uint8).reshape(1, -1)


COVERS = {
    "natural": natural(),
    "black": np.zeros((32, 32), np.uint8),
    "white": np.full((32, 32), 255, np.uint8),
    "black and white": np.tile(np.array([0, 255], np.uint8), (32, 32)),
    "clipped dark": natural(center=5),
    "clipped bright": natural(center=250),
    "peak 0, all used": every_value_used(0),
    "peak 1, all used": every_value_used(1),
    "peak 128, all used": every_value_used(128),
    "peak 254, all used": every_value_used(254),
    "peak 255, all used": every_value_used(255),
    "rarest above peak": rarest_next_to_peak(100, 101),
    "rarest below peak": rarest_next_to_peak(100, 99),
    "one row": np.full((1, 200), 7, np.uint8),
    "one column": np.full((200, 1), 7, np.uint8),
}


@pytest.mark.parametrize("cover", COVERS.values(), ids=COVERS.keys())
def test_round_trip_at_every_payload_size(cover):
    assert METHOD.capacity(cover) >= 16
    check_method(METHOD, cover)


@given(arrays(np.uint8, array_shapes(min_dims=2, max_dims=2, max_side=32)))
def test_round_trip_on_arbitrary_images(image):
    check_method(METHOD, image)


@given(
    seed=st.integers(0, 2**32 - 1),
    base=st.integers(0, 255),
    levels=st.integers(1, 256),
    skew=st.floats(1, 8),
    shape=st.tuples(st.integers(1, 48), st.integers(1, 48)),
)
def test_round_trip_on_peaked_images(seed, base, levels, skew, shape):
    # Peaked histograms, wrapped around the value range, so that most have capacity.
    random = np.random.default_rng(seed).random(shape)
    image = (base + (levels * random**skew).astype(int)) % 256
    check_method(METHOD, image.astype(np.uint8), seed=seed)


def test_small_images_have_no_capacity():
    for size in range(1, 60):
        cover = np.zeros((1, size), np.uint8)
        check_method(METHOD, cover)
        if size <= 16:
            assert METHOD.capacity(cover) == 0
            with pytest.raises(rdh.CapacityError):
                METHOD.embed(cover, b"")


def test_flat_histogram_has_no_capacity():
    cover = np.arange(256, dtype=np.uint8).repeat(4).reshape(32, 32)
    assert METHOD.capacity(cover) == 0
    with pytest.raises(rdh.CapacityError, match="side information"):
        METHOD.embed(cover, b"")


def test_capacity_is_peak_count_minus_side_information():
    # 1000 pixels follow the 16-pixel header, so size fields take 10 bits each.
    cover = np.full((8, 127), 50, np.uint8)
    assert METHOD.capacity(cover) == 1000 - (2 * 10 + 16)


@pytest.mark.parametrize("cover", COVERS.values(), ids=COVERS.keys())
def test_no_pixel_changes_by_more_than_one(cover):
    payload = bytes([0xFF]) * (METHOD.capacity(cover) // 8)
    marked = check_round_trip(METHOD, cover, payload)
    assert np.abs(marked.astype(int) - cover).max() <= 1


def test_marked_image_survives_a_lossless_file(tmp_path):
    cover = natural()
    rdh.io.write(tmp_path / "marked.png", METHOD.embed(cover, b"hello"))
    marked = rdh.io.read(tmp_path / "marked.png")
    payload, restored = rdh.HistogramShifting().extract(marked)
    assert payload == b"hello"
    assert np.array_equal(restored, cover)


@pytest.mark.parametrize(
    "image",
    [np.zeros((4, 4), np.uint8), np.zeros((32, 32), np.uint8), natural()],
    ids=["too small", "black", "natural"],
)
def test_unmarked_images_are_rejected(image):
    with pytest.raises(rdh.ExtractionError):
        METHOD.extract(image)


@given(
    name=st.sampled_from(sorted(COVERS)),
    changes=st.lists(
        st.tuples(st.integers(0, 199), st.integers(0, 255)), min_size=1, max_size=20
    ),
)
def test_damaged_images_never_cause_other_errors(name, changes):
    # The first 200 pixels hold the header and most of the side information.
    marked = METHOD.embed(COVERS[name], b"x")
    for position, value in changes:
        marked.flat[position] = value
    try:
        METHOD.extract(marked)
    except rdh.ExtractionError:
        pass
