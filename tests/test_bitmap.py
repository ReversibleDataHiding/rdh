import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from rdh.methods import _bitmap


@given(
    seed=st.integers(0, 2**32 - 1),
    shape=st.tuples(st.integers(0, 40), st.integers(0, 40)),
    density=st.floats(0, 1),
    coverage=st.floats(0, 1),
)
def test_round_trip_and_size_estimate(seed, shape, density, coverage):
    random = np.random.default_rng(seed)
    mask = random.random(shape) < coverage
    bitmap = mask & (random.random(shape) < density)
    bits = _bitmap.encode(bitmap, mask)
    assert np.array_equal(_bitmap.decode(bits, mask), bitmap)
    # The bits that follow the map in the stream must not matter.
    followed = np.concatenate([bits, np.ones(64, np.uint8)])
    assert np.array_equal(_bitmap.decode(followed, mask), bitmap)
    assert abs(bits.size - _bitmap.estimate_size(bitmap, mask)) < 4


def test_structure_is_compressed():
    bitmap = np.zeros((256, 256), bool)
    bitmap[64:192, 64:192] = True
    assert _bitmap.encode(bitmap, np.ones_like(bitmap)).size < 256 * 256 / 25


@pytest.mark.parametrize("size", [1, 8, 33, 97])
def test_padding_alone_decodes_to_an_empty_map(size):
    mask = np.ones((80, 97), dtype=bool)
    mask[::2, 1::3] = False
    bits = np.zeros(size, dtype=np.uint8)
    assert not _bitmap.decode(bits, mask).any()
