"""The checker must accept a correct method and reject each kind of broken one."""

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from hypothesis.extra.numpy import array_shapes, arrays
from toy import EvenLSB

from rdh.testing import check_method

COVER = np.full((8, 16), 100, dtype=np.uint8)

images = arrays(np.uint8, array_shapes(min_dims=2, max_dims=2, max_side=24))


@given(images, st.booleans())
def test_correct_method_passes(image, make_even):
    check_method(EvenLSB(), image & 0xFE if make_even else image)


class WrongPixel(EvenLSB):
    def _extract(self, marked):
        payload, restored = super()._extract(marked)
        restored[0, 0] ^= 2
        return payload, restored


class WrongPayload(EvenLSB):
    def _extract(self, marked):
        payload, restored = super()._extract(marked)
        return payload[:-1], restored


class ModifiesCover(EvenLSB):
    def _embed(self, cover, payload):
        marked = super()._embed(cover, payload)
        cover[0, 0] ^= 2
        return marked


class ModifiesMarked(EvenLSB):
    def _extract(self, marked):
        result = super()._extract(marked)
        marked[0, 0] ^= 2
        return result


class WrongDtype(EvenLSB):
    def _embed(self, cover, payload):
        return super()._embed(cover, payload).astype(np.int16)


class OverstatesCapacity(EvenLSB):
    def _capacity(self, cover):
        return super()._capacity(cover) + 8

    def _embed(self, cover, payload):
        from rdh import CapacityError

        if 8 * len(payload) > super()._capacity(cover):
            raise CapacityError("does not fit")
        return super()._embed(cover, payload)


class Truncates(EvenLSB):
    def embed(self, cover, payload):
        return super().embed(cover, payload[: self.capacity(cover) // 8])


@pytest.mark.parametrize(
    ("broken", "message"),
    [
        (WrongPixel, "at 1 pixel"),
        (WrongPayload, "payload differs"),
        (ModifiesCover, "modified the cover"),
        (ModifiesMarked, "modified the marked"),
        (WrongDtype, "marked image is int16"),
        (OverstatesCapacity, "rejected although capacity"),
        (Truncates, "did not raise CapacityError"),
    ],
)
def test_broken_methods_fail(broken, message):
    with pytest.raises(AssertionError, match=message):
        check_method(broken(), COVER.copy())
