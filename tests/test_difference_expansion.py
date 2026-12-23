import numpy as np
import pytest
from covers import COVERS, natural

import rdh
from rdh.testing import check_method, check_round_trip

METHOD = rdh.DifferenceExpansion()


@pytest.mark.parametrize(
    "name", ["smooth", "smooth dark", "smooth bright", "black", "peak 128, all used"]
)
def test_covers_with_room(name):
    # Keeps the shared round-trip tests from passing on empty images only.
    assert METHOD.capacity(COVERS[name]) >= 16


def test_white_image_has_no_capacity():
    # Raising the difference of two white pixels would push one above 255.
    assert METHOD.capacity(COVERS["white"]) == 0


def test_worked_example_from_the_method():
    # 206 and 201: average 203, difference 5. Embedding 1 gives 2 * 5 + 1 = 11,
    # which is 209 and 198.
    from rdh.methods._difference_expansion import _join, _split

    cover = np.array([[206, 201]], np.uint8)
    average, difference, changeable = _split(cover)
    assert (average.item(), difference.item(), changeable.item()) == (203, 5, True)
    assert _join(cover, average, 2 * difference + 1).tolist() == [[209, 198]]


def test_every_pixel_pair_is_restored():
    # All 65536 pairs, each among flat pairs that provide the room.
    left, right = np.divmod(np.arange(65536), 256)
    pairs = np.stack([left, right], axis=1).reshape(256, 512).astype(np.uint8)
    cover = np.hstack([pairs, np.full((256, 1024), 128, np.uint8)])
    assert METHOD.capacity(cover) > 0
    check_method(METHOD, cover)


def test_single_column_has_no_capacity():
    cover = np.full((200, 1), 7, np.uint8)
    assert METHOD.capacity(cover) == 0
    with pytest.raises(rdh.CapacityError):
        METHOD.embed(cover, b"")
    with pytest.raises(rdh.ExtractionError):
        METHOD.extract(cover)


def test_last_odd_column_is_untouched():
    cover = natural(spread=2, shape=(96, 129))
    marked = check_round_trip(METHOD, cover, b"hello")
    assert np.array_equal(marked[:, -1], cover[:, -1])


def test_smaller_payloads_distort_less():
    cover = natural(spread=3, shape=(128, 256))
    most = METHOD.capacity(cover) // 8

    def error(size):
        marked = METHOD.embed(cover, np.random.default_rng(0).bytes(size))
        return np.mean((marked.astype(int) - cover) ** 2)

    assert error(most // 4) < error(most // 2) < error(most)


def test_embedding_twice_can_be_undone_in_reverse():
    cover = natural(spread=2)
    once = METHOD.embed(cover, b"first")
    twice = METHOD.embed(once, b"second")
    second, back_once = METHOD.extract(twice)
    first, back = METHOD.extract(back_once)
    assert (first, second) == (b"first", b"second")
    assert np.array_equal(back, cover)


@pytest.mark.parametrize("value", [0, 1, 128, 255])
def test_unmarked_noise_is_rejected(value):
    cover = np.random.default_rng(value).integers(0, 256, (64, 64), np.uint8)
    with pytest.raises(rdh.ExtractionError):
        METHOD.extract(cover)


def test_small_payload_leaves_textured_areas_alone():
    # Flat rows have room for the payload, so the pairs that differ by 40 are not
    # expanded and only their lowest bit can change.
    cover = np.full((128, 128), 100, np.uint8)
    cover[96:, ::2] = 140
    marked = check_round_trip(METHOD, cover, b"hello")
    assert np.abs(marked.astype(int) - cover).max() <= 1
    full = check_round_trip(METHOD, cover, bytes(METHOD.capacity(cover) // 8))
    assert np.abs(full.astype(int) - cover).max() >= 20


def test_data_after_the_payload_is_rejected():
    marked = METHOD.embed(COVERS["black"], b"x")
    assert marked[-1, -2:].tolist() == [0, 0]
    marked[-1, -2] = 1  # the last pair now carries a 1 where only 0 is valid
    with pytest.raises(rdh.ExtractionError):
        METHOD.extract(marked)
