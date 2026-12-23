import numpy as np
import pytest
from covers import COVERS, natural

import rdh
from rdh.testing import check_method, check_round_trip

METHOD = rdh.HistogramShifting()


@pytest.mark.parametrize("cover", COVERS.values(), ids=COVERS.keys())
def test_every_cover_has_capacity(cover):
    assert METHOD.capacity(cover) >= 16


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


@pytest.mark.parametrize(
    "image",
    [np.zeros((4, 4), np.uint8), np.zeros((32, 32), np.uint8), natural()],
    ids=["too small", "black", "natural"],
)
def test_unmarked_images_are_rejected(image):
    with pytest.raises(rdh.ExtractionError):
        METHOD.extract(image)
