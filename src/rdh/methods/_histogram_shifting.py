"""Histogram shifting (Ni, Shi, Ansari and Su, 2006)."""

from typing import NamedTuple

import numpy as np
from numpy.typing import NDArray

from rdh.errors import CapacityError, ExtractionError
from rdh.methods._base import Image, ReversibleMethod

# The first pixels carry the peak and minimum values, 8 bits each, in their LSBs.
_HEADER = 16

Bits = NDArray[np.uint8]


class _Plan(NamedTuple):
    peak: int
    minimum: int
    room: int  # payload bits left after side information; negative if it does not fit


def _to_bits(value: int, width: int) -> Bits:
    return np.array([value >> i & 1 for i in reversed(range(width))], dtype=np.uint8)


def _to_int(bits: Bits) -> int:
    return int("".join(map(str, bits.tolist())), 2)


def _plan(body: Image) -> _Plan:
    """Choose the peak and minimum values that leave the most room for payload."""
    width = body.size.bit_length()
    counts = np.bincount(body, minlength=256).astype(np.int64)
    values = np.arange(256)
    peak, minimum = values[:, None], values[None, :]
    distance = np.abs(peak - minimum)

    # Fixed fields, plus one recorded position per pixel already at the minimum.
    room = counts[:, None] - (2 * width + _HEADER) - width * counts[None, :]

    # If an occupied minimum were next to the peak, its pixels would look like
    # embedded ones, and the list that tells them apart could not be read.
    valid = (distance >= 2) | ((distance == 1) & (counts[None, :] == 0))

    # Among equally roomy pairs, prefer the one that shifts the fewest pixels.
    cumulative = np.cumsum(counts)
    low, high = np.minimum(peak, minimum), np.maximum(peak, minimum)
    shifted = cumulative[np.maximum(high - 1, 0)] - cumulative[low]
    score = np.where(valid, room * (body.size + 1) - shifted, np.iinfo(np.int64).min)

    best = np.unravel_index(np.argmax(score), score.shape)
    return _Plan(int(best[0]), int(best[1]), int(room[best]))


class HistogramShifting(ReversibleMethod):
    """Histogram shifting with one peak and minimum pair.

    The most common pixel value (the peak) carries the payload. Values between the
    peak and a rare or unused value (the minimum) move one step towards the minimum,
    which frees the value next to the peak. A peak pixel then encodes 0 by staying
    and 1 by moving into the freed value.

    No pixel changes by more than one grey level, so the PSNR of the marked image is
    always at least 48.13 dB. Pixels only move towards an existing value between 0
    and 255, so overflow and underflow cannot occur.

    Limits: the capacity is bounded by the count of the most common pixel value, so
    it is low for images with a flat histogram. The paper also describes using
    several peak and minimum pairs for more capacity; this class uses one.

    Differences from the paper: the paper sends the peak and minimum values
    separately. Here they are stored in the least significant bits of the first 16
    pixels, whose original bits are embedded ahead of the payload. ``capacity``
    already excludes this side information. The pair is chosen for the largest
    usable payload, which is not always the highest peak and lowest minimum.

    Reference:
        Z. Ni, Y.-Q. Shi, N. Ansari and W. Su, "Reversible data hiding", IEEE
        Transactions on Circuits and Systems for Video Technology, vol. 16, no. 3,
        pp. 354-362, 2006.
    """

    # Bits embedded in the peak pixels, in raster order, where w is the bit length
    # of the number of pixels after the header:
    #   payload size in bytes (w) | number of recorded positions (w)
    #   | original LSBs of the header pixels (16) | positions (w each) | payload
    # Unused peak pixels hold 0.

    def _capacity(self, cover: Image) -> int:
        if cover.size <= _HEADER:
            return 0
        return max(0, _plan(cover.ravel()[_HEADER:]).room)

    def _embed(self, cover: Image, payload: bytes) -> Image:
        if cover.size <= _HEADER:
            raise CapacityError(f"image must have more than {_HEADER} pixels")
        marked = cover.flatten()
        header, body = marked[:_HEADER], marked[_HEADER:]
        peak, minimum, room = _plan(body)
        if room < 0:
            raise CapacityError("the side information does not fit in the image")

        width = body.size.bit_length()
        recorded = np.flatnonzero(body == minimum)
        stream = np.concatenate(
            [
                _to_bits(len(payload), width),
                _to_bits(recorded.size, width),
                header & 1,
                *(_to_bits(int(position), width) for position in recorded),
                np.unpackbits(np.frombuffer(payload, dtype=np.uint8)),
            ]
        )

        carriers = np.flatnonzero(body == peak)[: stream.size]
        if peak < minimum:
            body[(body > peak) & (body < minimum)] += 1
            body[carriers] += stream
        else:
            body[(body < peak) & (body > minimum)] -= 1
            body[carriers] -= stream

        fields = np.concatenate([_to_bits(peak, 8), _to_bits(minimum, 8)])
        header[:] = (header & 0xFE) | fields
        return marked.reshape(cover.shape)

    def _extract(self, marked: Image) -> tuple[bytes, Image]:
        if marked.size <= _HEADER:
            raise ExtractionError(f"image must have more than {_HEADER} pixels")
        restored = marked.flatten()
        header, body = restored[:_HEADER], restored[_HEADER:]
        peak, minimum = _to_int(header[:8] & 1), _to_int(header[8:] & 1)
        if peak == minimum:
            raise ExtractionError("the header is not valid")
        moved = peak + 1 if peak < minimum else peak - 1

        width = body.size.bit_length()
        carriers = body[(body == peak) | (body == moved)]
        stream = (carriers == moved).astype(np.uint8)
        start = 2 * width + _HEADER
        if stream.size < start:
            raise ExtractionError("the side information is incomplete")
        size = _to_int(stream[:width])
        count = _to_int(stream[width : 2 * width])
        lsbs = stream[2 * width : start]
        middle = start + count * width
        end = middle + 8 * size
        if end > stream.size or stream[end:].any():
            raise ExtractionError("the side information is not consistent")

        recorded = np.array(
            [_to_int(row) for row in stream[start:middle].reshape(count, width)],
            dtype=np.int64,
        )
        if count and (
            moved == minimum
            or recorded[-1] >= body.size
            or np.any(np.diff(recorded) <= 0)
            or np.any(body[recorded] != minimum)
        ):
            raise ExtractionError("the recorded positions are not valid")

        if peak < minimum:
            body[(body > peak) & (body <= minimum)] -= 1
        else:
            body[(body < peak) & (body >= minimum)] += 1
        body[recorded] = minimum
        header[:] = (header & 0xFE) | lsbs
        return np.packbits(stream[middle:end]).tobytes(), restored.reshape(marked.shape)
