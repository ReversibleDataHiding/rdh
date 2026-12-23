"""Fixed-width integers as arrays of bits, most significant bit first."""

import numpy as np
from numpy.typing import NDArray

Bits = NDArray[np.uint8]


def to_bits(value: int, width: int) -> Bits:
    return np.array([value >> i & 1 for i in reversed(range(width))], dtype=np.uint8)


def to_int(bits: Bits) -> int:
    return int("".join(map(str, bits.tolist())), 2)
