"""Lossless compression of the binary maps that some methods must embed.

An adaptive binary arithmetic coder predicts each entry from its left, upper-left,
upper and upper-right neighbours, much like JBIG2 does with a larger neighbourhood.
Everything is integer arithmetic, so the output is the same on every platform.

Both sides know ``mask``; entries outside it must be False and cost nothing.
"""

from math import lgamma, log, pi

import numpy as np
from numpy.typing import NDArray

from rdh.methods._bits import Bits

Bitmap = NDArray[np.bool_]

_CONTEXTS = 16
_PRECISION = 48
_TOP = 1 << _PRECISION
_HALF = _TOP >> 1
_QUARTER = _TOP >> 2


def _contexts(bitmap: Bitmap) -> NDArray[np.int64]:
    padded = np.pad(bitmap.astype(np.int64), ((1, 0), (1, 1)))
    left, above = padded[1:, :-2], padded[:-1]
    return left + 2 * above[:, :-2] + 4 * above[:, 1:-1] + 8 * above[:, 2:]


def estimate_size(bitmap: Bitmap, mask: Bitmap) -> float:
    """Return the size ``encode`` would produce, to within a few bits, but faster."""
    symbols = 2 * _contexts(bitmap)[mask] + bitmap[mask]
    counts = np.bincount(symbols, minlength=2 * _CONTEXTS).reshape(-1, 2).tolist()
    # Code length of an adaptive model whose counts start at one half.
    nats = sum(
        lgamma(zeros + ones + 1) + log(pi) - lgamma(zeros + 0.5) - lgamma(ones + 0.5)
        for zeros, ones in counts
    )
    return nats / log(2)


def encode(bitmap: Bitmap, mask: Bitmap) -> Bits:
    """Compress ``bitmap``."""
    out: list[int] = []
    counts = [[1, 1] for _ in range(_CONTEXTS)]  # in halves
    low, high, pending = 0, _TOP - 1, 0

    contexts, symbols = _contexts(bitmap)[mask].tolist(), bitmap[mask].tolist()
    for context, symbol in zip(contexts, symbols, strict=True):
        count = counts[context]
        split = low + (high - low + 1) * count[0] // (count[0] + count[1])
        if symbol:
            low = split
        else:
            high = split - 1
        count[symbol] += 2

        while True:
            if high < _HALF:
                out.append(0)
                out.extend([1] * pending)
                pending = 0
            elif low >= _HALF:
                out.append(1)
                out.extend([0] * pending)
                pending = 0
                low -= _HALF
                high -= _HALF
            elif low >= _QUARTER and high < _HALF + _QUARTER:
                pending += 1
                low -= _QUARTER
                high -= _QUARTER
            else:
                break
            low, high = 2 * low, 2 * high + 1

    last = int(low >= _QUARTER)
    out.append(last)
    out.extend([1 - last] * (pending + 1))
    return np.array(out, dtype=np.uint8)


def decode(bits: Bits, mask: Bitmap) -> Bitmap:
    """Invert ``encode``. Damaged input gives a wrong bitmap, not an error."""
    source = iter(bits.tolist())
    counts = [[1, 1] for _ in range(_CONTEXTS)]
    low, high, value = 0, _TOP - 1, 0
    for _ in range(_PRECISION):
        value = 2 * value + next(source, 0)

    # A flat copy with one row of padding above and one column on each side.
    rows, columns = mask.shape
    stride = columns + 2
    cells = bytearray((rows + 1) * stride)
    row, column = np.nonzero(mask)
    for cell in ((row + 1) * stride + column + 1).tolist():
        above = cell - stride
        context = (
            cells[cell - 1]
            + 2 * cells[above - 1]
            + 4 * cells[above]
            + 8 * cells[above + 1]
        )
        count = counts[context]
        split = low + (high - low + 1) * count[0] // (count[0] + count[1])
        if value >= split:
            cells[cell] = 1
            count[1] += 2
            low = split
        else:
            count[0] += 2
            high = split - 1

        while True:
            if high < _HALF:
                pass
            elif low >= _HALF:
                low -= _HALF
                high -= _HALF
                value -= _HALF
            elif low >= _QUARTER and high < _HALF + _QUARTER:
                low -= _QUARTER
                high -= _QUARTER
                value -= _QUARTER
            else:
                break
            low, high = 2 * low, 2 * high + 1
            value = 2 * value + next(source, 0)

    decoded = np.frombuffer(cells, dtype=np.uint8).reshape(rows + 1, stride)
    return decoded[1:, 1:-1].astype(bool)
