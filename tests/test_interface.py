import numpy as np
import pytest
from toy import EvenLSB

import rdh

COVER = np.zeros((8, 8), dtype=np.uint8)


@pytest.mark.parametrize(
    ("image", "error"),
    [
        ([[0, 0]], TypeError),
        (np.zeros((8, 8)), TypeError),
        (np.zeros((8, 8), dtype=np.uint16), TypeError),
        (np.zeros((8, 8, 3), dtype=np.uint8), ValueError),
        (np.zeros((0, 8), dtype=np.uint8), ValueError),
    ],
)
def test_invalid_images_are_rejected(image, error):
    method = EvenLSB()
    for call in (
        lambda: method.capacity(image),
        lambda: method.embed(image, b""),
        lambda: method.extract(image),
    ):
        with pytest.raises(error):
            call()


def test_payload_must_be_bytes():
    with pytest.raises(TypeError, match="payload must be bytes"):
        EvenLSB().embed(COVER, "text")


def test_oversized_payload_reports_both_sizes():
    with pytest.raises(rdh.CapacityError, match="needs 40 bits .* hold 32"):
        EvenLSB().embed(COVER, b"12345")


def test_interface_cannot_be_instantiated():
    with pytest.raises(TypeError):
        rdh.ReversibleMethod()
