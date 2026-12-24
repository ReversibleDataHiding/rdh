import numpy as np
import pytest
from covers import COVERS, natural
from hypothesis import given
from hypothesis import strategies as st

import rdh
from rdh.testing import check_method, check_round_trip

METHOD = rdh.PredictionErrorExpansion()


def threshold_of(marked):
    return int("".join(str(bit) for bit in marked.ravel()[:8] & 1), 2)


@pytest.mark.parametrize(
    "name",
    ["smooth", "smooth dark", "smooth bright", "natural", "black"],
)
def test_covers_with_room(name):
    # Keeps the shared round-trip tests from passing on empty images only.
    assert METHOD.capacity(COVERS[name]) >= 16


def test_white_image_has_no_capacity():
    assert METHOD.capacity(COVERS["white"]) == 0


def test_prediction_follows_edges():
    from rdh.methods._prediction_error_expansion import _predict

    left, above, corner = np.array([[10, 90, 50], [90, 10, 54], [90, 90, 52]])[
        [0, 1, 2]
    ]
    # Edges take the smaller neighbour; smooth areas take left + above - corner.
    assert _predict(left, above, corner).tolist() == [10, 10, 52]


def test_errors_change_as_in_the_paper():
    # A flat image: every error is 0, which becomes 0 or 1.
    cover = np.full((40, 40), 100, np.uint8)
    payload = b"\xa5\x3c"
    marked = check_round_trip(METHOD, cover, payload)
    header = 8 + 2 * cover.size.bit_length()
    carried = (marked[1:] if header <= 40 else marked[2:]).ravel()
    assert set(np.unique(carried)) <= {100, 101}
    bits = np.unpackbits(np.frombuffer(payload, np.uint8))
    assert np.array_equal(carried[header:][: bits.size] - 100, bits)
    assert np.all(carried[header + bits.size :] == 100)


@pytest.mark.parametrize("name", ["smooth", "natural", "smooth dark"])
def test_change_is_limited_by_the_threshold(name):
    cover = COVERS[name]
    for share in (0.1, 0.5, 1):
        size = int(share * METHOD.capacity(cover)) // 8
        payload = np.random.default_rng(1).bytes(size)
        marked = check_round_trip(METHOD, cover, payload)
        assert np.abs(marked.astype(int) - cover).max() <= threshold_of(marked)


def test_small_payload_uses_the_lowest_threshold_and_few_pixels():
    cover = natural(spread=2)
    marked = check_round_trip(METHOD, cover, b"x")
    assert threshold_of(marked) == 1
    assert np.array_equal(marked[10:], cover[10:])


@given(
    seed=st.integers(0, 2**32 - 1),
    shape=st.tuples(st.integers(4, 40), st.integers(1, 60)),
    edge=st.sampled_from([0, 255]),
    share=st.floats(0, 1),
)
def test_overflow_map(seed, shape, edge, share):
    # Smooth images with scattered saturated pixels, which have to be skipped.
    random = np.random.default_rng(seed)
    cover = random.integers(126, 129, shape)
    cover = np.where(random.random(shape) < 0.1 * share, edge, cover)
    check_method(METHOD, cover.astype(np.uint8), seed=seed)


def test_large_overflow_map_reserves_more_rows():
    random = np.random.default_rng(0)
    cover = random.integers(127, 129, (200, 64))
    cover[random.random(cover.shape) < 0.05] = 255
    cover = cover.astype(np.uint8)
    marked = check_round_trip(METHOD, cover, b"hello")
    width = cover.size.bit_length()
    size = int(
        "".join(str(b) for b in marked.ravel()[8 + width : 8 + 2 * width] & 1), 2
    )
    assert size > 10 * 64
    check_method(METHOD, cover)


@pytest.mark.parametrize("seed", range(4))
def test_unmarked_noise_is_rejected(seed):
    noise = np.random.default_rng(seed).integers(0, 256, (64, 64), np.uint8)
    with pytest.raises(rdh.ExtractionError):
        METHOD.extract(noise)


def test_missing_bit_is_rejected():
    cover = np.full((40, 40), 100, np.uint8)
    marked = METHOD.embed(cover, b"\xff")
    last = np.flatnonzero(marked[1:] == 101)[-1]
    marked[1:].reshape(-1)[last] = 200  # too far from its prediction to carry a bit
    with pytest.raises(rdh.ExtractionError, match="not consistent"):
        METHOD.extract(marked)


@pytest.mark.parametrize("layout", ["transpose", "fortran", "strided"])
@pytest.mark.parametrize("size", [0, 5, None])
def test_embedding_is_independent_of_memory_layout(layout, size):
    image = natural(shape=(128, 96), spread=3)
    cover = {
        "transpose": image.T,
        "fortran": np.asfortranarray(image),
        "strided": image[::-1, ::2],
    }[layout]
    reference = np.ascontiguousarray(cover)
    capacity = METHOD.capacity(reference)
    assert capacity >= 40 and METHOD.capacity(cover) == capacity
    payload = bytes([0xA5]) * (capacity // 8 if size is None else size)
    marked = METHOD.embed(cover, payload)
    assert np.array_equal(marked, METHOD.embed(reference, payload))
    decoded, restored = METHOD.extract(np.asfortranarray(marked))
    assert decoded == payload
    assert np.array_equal(restored, reference)
    assert np.array_equal(cover, reference)
