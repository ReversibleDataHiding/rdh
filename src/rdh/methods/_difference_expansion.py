"""Difference expansion (Tian, 2003)."""

from typing import NamedTuple

import numpy as np
from numpy.typing import NDArray

from rdh.errors import CapacityError, ExtractionError
from rdh.methods import _bitmap
from rdh.methods._base import Image, ReversibleMethod
from rdh.methods._bitmap import Bitmap
from rdh.methods._bits import Bits, to_bits, to_int

Integers = NDArray[np.int64]


class _Pairs(NamedTuple):
    """Horizontal pixel pairs as an integer average and a difference."""

    average: Integers
    difference: Integers
    changeable: Bitmap  # the lowest bit of the difference can be replaced


def _split(image: Image) -> _Pairs:
    even = image.shape[1] // 2 * 2
    left = image[:, 0:even:2].astype(np.int64)
    right = image[:, 1:even:2].astype(np.int64)
    average, difference = (left + right) >> 1, left - right
    return _Pairs(average, difference, _fits(average, difference >> 1))


def _fits(average: Integers, half: Integers) -> Bitmap:
    """Whether ``2 * half + bit`` keeps both pixels in 0..255 for either bit."""
    limit = np.minimum(2 * (255 - average), 2 * average + 1)
    return np.maximum(np.abs(2 * half), np.abs(2 * half + 1)) <= limit


def _join(image: Image, average: Integers, difference: Integers) -> Image:
    result = image.copy()
    even = image.shape[1] // 2 * 2
    result[:, 0:even:2] = average + ((difference + 1) >> 1)
    result[:, 1:even:2] = average - (difference >> 1)
    return result


class _Candidate(NamedTuple):
    threshold: int
    room: float  # estimated payload bits


class _Encoder:
    """Everything about one cover image that does not depend on the payload."""

    def __init__(self, cover: Image) -> None:
        self.pairs = _split(cover)
        average, difference, changeable = self.pairs
        self.width = difference.size.bit_length()
        self.carriers = int(np.count_nonzero(changeable))
        self.expandable = _fits(average, difference)
        # A difference of -1 expands as cheaply as 0. Both must always be expanded
        # when possible, or ``extract`` would mistake them for 1 and -2.
        self.magnitude = np.where(difference == -1, 0, np.abs(difference))
        # Replacing the lowest bit of 1 or -2 loses nothing, because the result can
        # only come from that value. For the rest the bit has to be saved.
        self.ambiguous = changeable & (difference != 1) & (difference != -2)

    def selected(self, threshold: int) -> Bitmap:
        return self.expandable & (self.magnitude <= threshold)

    def saved(self, selected: Bitmap) -> Bits:
        saved = self.pairs.difference[self.ambiguous & ~selected] & 1
        return saved.astype(np.uint8)

    def candidates(self) -> list[_Candidate]:
        """Return every threshold that makes a difference, in ascending order."""
        result = []
        for threshold in np.unique(self.magnitude[self.expandable]).tolist():
            selected = self.selected(threshold)
            side = 2 * self.width + np.count_nonzero(self.ambiguous & ~selected)
            size = _bitmap.estimate_size(selected, self.pairs.changeable)
            result.append(_Candidate(threshold, self.carriers - side - size))
        return result

    def side_information(self, threshold: int) -> tuple[Bitmap, Bits, Bits, int]:
        """Return the selection, its map, the saved bits and the exact room left."""
        selected = self.selected(threshold)
        location_map = _bitmap.encode(selected, self.pairs.changeable)
        saved = self.saved(selected)
        used = 2 * self.width + location_map.size + saved.size
        return selected, location_map, saved, self.carriers - used


def _roomiest(candidates: list[_Candidate]) -> int:
    return max(candidates, key=lambda candidate: candidate.room).threshold


class DifferenceExpansion(ReversibleMethod):
    """Difference expansion on horizontal pixel pairs.

    Each pair of neighbouring pixels is described by its average and difference.
    Doubling the difference frees its lowest bit for data, while the average stays
    the same. Pairs with small differences are expanded first, and only as many
    difference values are used as the payload needs, which limits the distortion.

    A pair is left alone if changing it could push a pixel outside 0..255, so
    overflow and underflow cannot occur.

    Limits: one pass holds less than 0.5 bits per pixel. For more, embed again into
    the marked image and extract in reverse order. Expanded pairs can change by many
    grey levels, so distortion is much higher than with histogram shifting. A map of
    the expanded pairs has to be embedded too, which makes very small payloads
    inefficient and can leave noisy, small or heavily clipped images with no
    capacity. An all-white image has none, because no pair can change without
    overflowing. In an image with an odd number of columns the last column is not
    used.

    Differences from the paper: the paper compresses the map with JBIG2 or run
    lengths, and this class uses a small context-based arithmetic coder. The map
    also skips pairs that cannot be changed, because ``extract`` can recognise them.
    ``capacity`` already excludes the map and all other side information.

    Reference:
        J. Tian, "Reversible data embedding using a difference expansion", IEEE
        Transactions on Circuits and Systems for Video Technology, vol. 13, no. 8,
        pp. 890-896, 2003.
    """

    # Bits placed in the lowest bit of every changeable difference, in raster order,
    # where w is the bit length of the number of pairs:
    #   size of the map in bits (w) | payload size in bytes (w) | compressed map
    #   | saved lowest bits | payload
    # Unused positions hold 0. A changeable pair stays changeable after embedding,
    # so ``extract`` finds the same positions.

    def _capacity(self, cover: Image) -> int:
        encoder = _Encoder(cover)
        candidates = encoder.candidates()
        if not candidates:
            return 0
        return max(0, encoder.side_information(_roomiest(candidates))[3])

    def _embed(self, cover: Image, payload: bytes) -> Image:
        encoder = _Encoder(cover)
        candidates = encoder.candidates()
        if not candidates:
            raise CapacityError("the image has no expandable pixel pairs")

        # Try the least distortion first. The estimates can be off by a few bits, so
        # end with the threshold that ``capacity`` is based on.
        needed = 8 * len(payload)
        thresholds = [c.threshold for c in candidates if c.room >= needed]
        for threshold in [*thresholds, _roomiest(candidates)]:
            selected, location_map, saved, room = encoder.side_information(threshold)
            if room >= needed:
                break
        else:
            raise CapacityError("the side information does not fit in the image")

        stream = np.zeros(encoder.carriers, dtype=np.int64)
        content = np.concatenate(
            [
                to_bits(location_map.size, encoder.width),
                to_bits(len(payload), encoder.width),
                location_map,
                saved,
                np.unpackbits(np.frombuffer(payload, dtype=np.uint8)),
            ]
        )
        stream[: content.size] = content

        average, difference, changeable = encoder.pairs
        half = np.where(selected, difference, difference >> 1)
        marked = difference.copy()
        marked[changeable] = 2 * half[changeable] + stream
        return _join(cover, average, marked)

    def _extract(self, marked: Image) -> tuple[bytes, Image]:
        average, difference, changeable = _split(marked)
        width = difference.size.bit_length()
        stream = (difference[changeable] & 1).astype(np.uint8)
        start = 2 * width
        if width == 0 or stream.size < start:
            raise ExtractionError("the image is too small to hold a payload")
        map_end = start + to_int(stream[:width])
        size = 8 * to_int(stream[width:start])
        if map_end + size > stream.size:
            raise ExtractionError("the side information is not consistent")

        selected = _bitmap.decode(stream[start:map_end], changeable)
        half = difference >> 1
        replaced = changeable & ~selected
        ambiguous = replaced & (half != 0) & (half != -1)
        saved_end = map_end + int(np.count_nonzero(ambiguous))
        end = saved_end + size
        if end > stream.size or stream[end:].any():
            raise ExtractionError("the side information is not consistent")

        original = difference.copy()
        original[selected] = half[selected]
        original[replaced & (half == 0)] = 1
        original[replaced & (half == -1)] = -2
        original[ambiguous] = 2 * half[ambiguous] + stream[map_end:saved_end]
        payload = np.packbits(stream[saved_end:end]).tobytes()
        return payload, _join(marked, average, original)
