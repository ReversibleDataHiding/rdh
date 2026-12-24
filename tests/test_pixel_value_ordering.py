import numpy as np
import pytest
from covers import COVERS, natural
from hypothesis import given
from hypothesis import strategies as st

import rdh
from rdh.methods._pixel_value_ordering import _split, _widen
from rdh.testing import check_method, check_round_trip

METHOD = rdh.PixelValueOrdering()
SIZES = [(height, width) for height in range(2, 6) for width in range(2, 6)]


def header(marked):
    """Return the block size, noise limit, end and map size from the first pixels."""
    width = marked.size.bit_length()
    fields = np.split(marked.ravel()[: 12 + 2 * width] & 1, [2, 4, 12, 12 + width])
    values = [int("".join(map(str, field)), 2) for field in fields]
    return (values[0] + 2, values[1] + 2), *values[2:]


@pytest.mark.parametrize("name", ["smooth", "smooth dark", "smooth bright"])
def test_covers_with_room(name):
    # Keeps the shared round-trip tests from passing on empty images only.
    assert METHOD.capacity(COVERS[name]) >= 100


@pytest.mark.parametrize("name", ["black", "white"])
def test_flat_images_have_no_capacity(name):
    assert METHOD.capacity(COVERS[name]) == 0


def test_blocks_change_as_in_the_paper():
    # Gaps of 1 can carry a bit, larger gaps make room and equal pixels stay.
    image = np.array([[10, 12, 7, 5], [11, 13, 5, 9]], np.uint8)
    blocks = _split(image, (2, 2), 0)
    assert blocks.values.tolist() == [[10, 11, 12, 13], [5, 5, 7, 9]]
    assert blocks.gaps.tolist() == [[1, 1], [2, 0]]
    assert blocks.noise.tolist() == [1, 2]
    _widen(image, blocks, np.array([[1, 1], [1, 0]]))
    assert image.tolist() == [[9, 12, 7, 5], [11, 14, 5, 10]]


@pytest.mark.parametrize("block", SIZES, ids=str)
@pytest.mark.parametrize("name", ["smooth", "smooth bright"])
def test_round_trip_with_every_block_size(block, name):
    method = rdh.PixelValueOrdering(block)
    assert method.capacity(COVERS[name]) > 0
    check_method(method, COVERS[name])
    assert header(method.embed(COVERS[name], b""))[0] == block


@pytest.mark.parametrize("name", ["smooth", "smooth dark", "natural"])
def test_no_pixel_changes_by_more_than_one(name):
    cover = COVERS[name]
    payload = np.random.default_rng(1).bytes(METHOD.capacity(cover) // 8)
    marked = check_round_trip(METHOD, cover, payload)
    assert np.abs(marked.astype(int) - cover).max() <= 1


@given(
    seed=st.integers(0, 2**32 - 1),
    shape=st.tuples(st.integers(6, 60), st.integers(2, 60)),
    edge=st.sampled_from([0, 255]),
    share=st.floats(0, 0.05),
)
def test_blocks_at_the_ends_of_the_range_are_skipped(seed, shape, edge, share):
    random = np.random.default_rng(seed)
    cover = random.integers(126, 130, shape)
    cover = np.where(random.random(shape) < share, edge, cover)
    check_method(METHOD, cover.astype(np.uint8), seed=seed)


def test_map_of_skipped_blocks_is_used():
    cover = natural(spread=2)
    cover[20:90:7, 5:120:9] = 255
    marked = check_round_trip(METHOD, cover, b"hello")
    assert header(marked)[3] > 0
    assert np.all(marked[cover == 255] == 255)
    check_method(METHOD, cover)


def test_smooth_blocks_are_used_first():
    # The right half is noisy, and the payload fits in the left half.
    cover = natural(spread=1, shape=(128, 128))
    cover[:, 64:] = natural(spread=30, shape=(128, 64))
    marked = check_round_trip(METHOD, cover, b"hello")
    assert header(marked)[1] < 10
    assert np.mean(marked[3:, 64:] != cover[3:, 64:]) < 0.01


def test_block_size_is_chosen_for_low_distortion():
    cover = natural(spread=2, shape=(128, 256))
    payload = np.random.default_rng(0).bytes(METHOD.capacity(cover) // 32)

    def changed(method):
        return np.count_nonzero(method.embed(cover, payload) != cover)

    fixed = [
        changed(rdh.PixelValueOrdering(block))
        for block in SIZES
        if rdh.PixelValueOrdering(block).capacity(cover) >= 8 * len(payload)
    ]
    assert len(fixed) > 1
    assert changed(METHOD) <= 1.05 * min(fixed)


def test_block_size_is_read_from_the_image():
    cover = COVERS["smooth"]
    marked = rdh.PixelValueOrdering((2, 3)).embed(cover, b"hello")
    payload, restored = rdh.PixelValueOrdering((4, 4)).extract(marked)
    assert payload == b"hello"
    assert np.array_equal(restored, cover)


@pytest.mark.parametrize("block", [(1, 4), (2, 6), (2,), (2, 2, 2)])
def test_invalid_block_sizes(block):
    with pytest.raises(ValueError, match="block must be"):
        rdh.PixelValueOrdering(block)


def test_missing_bit_is_rejected():
    marked = METHOD.embed(COVERS["smooth"], b"hello")
    block, noise_limit, end, _ = header(marked)
    blocks = _split(marked, block, 1)
    # Widen a gap that carried a bit so that it no longer does.
    carried = (blocks.gaps == 2) & (blocks.noise <= noise_limit)[:, None]
    carrier = np.flatnonzero(carried.ravel()[:end])[0]
    change = np.zeros_like(blocks.gaps)
    change.ravel()[carrier] = 5
    _widen(marked, blocks, change)
    with pytest.raises(rdh.ExtractionError, match="not consistent"):
        METHOD.extract(marked)


def test_map_cost_can_fall_at_a_lower_noise_limit():
    from rdh.methods._pixel_value_ordering import _Encoder

    image = np.full((96, 96), 100, np.uint8)
    image[1::2, 1::2] = 101
    image[40:] = np.random.default_rng(0).integers(0, 256, (56, 96), dtype=np.uint8)
    encoder = _Encoder(image)
    block = (2, 2)
    smooth = encoder.layout(block, 1, exact=True)
    all_blocks = encoder.layout(block, 255, exact=True)
    assert smooth.room > all_blocks.room
    method = rdh.PixelValueOrdering(block)
    payload = bytes(method.capacity(image) // 8)
    received, restored = method.extract(method.embed(image, payload))
    assert received == payload and np.array_equal(restored, image)
