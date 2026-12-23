"""Prediction-error expansion (Thodi and Rodriguez, 2007)."""

from typing import NamedTuple

import numpy as np
from numpy.typing import NDArray

from rdh.errors import CapacityError, ExtractionError
from rdh.methods import _bitmap
from rdh.methods._base import Image, ReversibleMethod
from rdh.methods._bitmap import Bitmap
from rdh.methods._bits import Bits, to_bits, to_int

Integers = NDArray[np.int64]

_THRESHOLD_BITS = 8
_LARGEST_THRESHOLD = 32


def _predict(left: Integers, above: Integers, corner: Integers) -> Integers:
    """Median edge detector: the median of left, above and left + above - corner."""
    low, high = np.minimum(left, above), np.maximum(left, above)
    return np.maximum(low, np.minimum(high, left + above - corner))


def _header_size(image: Image) -> int:
    return _THRESHOLD_BITS + 2 * image.size.bit_length()


def _with_context(image: Image, top: int) -> Integers:
    """Return the rows from ``top`` on, with the row above them for prediction.

    That row stores side information in its lowest bits, so they are cleared.
    """
    work = image[top - 1 :].astype(np.int64)
    work[0] &= ~1
    return work


class _Layout(NamedTuple):
    """Where everything goes for one threshold. Independent of the payload."""

    threshold: int
    top: int  # rows above this one hold side information in their lowest bits
    location_map: Bits  # including padding
    errors: Integers
    skipped: Bitmap
    carriers: Bitmap
    room: int  # payload bits, negative if the side information does not fit


class _Encoder:
    def __init__(self, cover: Image) -> None:
        self.cover = cover
        self.header = _header_size(cover)
        self.errors: dict[int, Integers] = {}

    def prediction_errors(self, top: int) -> Integers:
        if top not in self.errors:
            work = _with_context(self.cover, top)
            above = work[:-1]
            left = np.hstack([above[:, :1], work[1:, :-1]])
            corner = np.hstack([above[:, :1], above[:, :-1]])
            self.errors[top] = work[1:] - _predict(left, above, corner)
        return self.errors[top]

    def layout(self, threshold: int, *, exact: bool) -> _Layout | None:
        """Return the layout, or None if no rows are left for the payload.

        If not ``exact``, the map has about the right size but no useful content.
        """
        rows, columns = self.cover.shape
        top = -(-self.header // columns)
        while top < rows:
            errors = self.prediction_errors(top)
            inside = (errors >= -threshold) & (errors < threshold)
            lowest = np.where(
                inside, errors, np.where(errors < 0, -threshold, threshold)
            )
            highest = lowest + inside
            pixels = self.cover[top:].astype(np.int64)
            skipped = (pixels + lowest < 0) | (pixels + highest > 255)

            everywhere = np.ones_like(skipped)
            if not skipped.any():
                location_map = np.zeros(0, np.uint8)
            elif exact:
                location_map = _bitmap.encode(skipped, everywhere)
            else:
                size = round(_bitmap.estimate_size(skipped, everywhere))
                location_map = np.zeros(size, np.uint8)

            needed = -(-(self.header + location_map.size) // columns)
            if needed <= top:
                # Pad the map if it no longer reaches the last reserved row, because
                # ``extract`` derives the number of rows from its size.
                shortest = max(0, (top - 1) * columns + 1 - self.header)
                padding = max(0, shortest - location_map.size)
                location_map = np.pad(location_map, (0, padding))
                carriers = inside & ~skipped
                side = self.header + location_map.size
                room = int(np.count_nonzero(carriers)) - side
                return _Layout(
                    threshold, top, location_map, errors, skipped, carriers, room
                )
            top = needed
        return None

    def candidates(self) -> list[_Layout]:
        """Return approximate layouts for all thresholds, in ascending order."""
        layouts = (
            self.layout(threshold, exact=False)
            for threshold in range(1, _LARGEST_THRESHOLD + 1)
        )
        return [layout for layout in layouts if layout is not None]


def _roomiest(candidates: list[_Layout]) -> int:
    return max(candidates, key=lambda layout: layout.room).threshold


class PredictionErrorExpansion(ReversibleMethod):
    """Prediction-error expansion with histogram shifting and an overflow map.

    Each pixel is predicted from its left, upper and upper-left neighbours with the
    median edge detector. Prediction errors in ``[-threshold, threshold)`` are doubled
    and carry one bit, and the others move outwards by ``threshold`` to make room.
    ``embed`` uses the lowest threshold with enough room, and leaves every pixel
    after the end of the payload unchanged.

    No pixel changes by more than the threshold, which is at most 32. Pixels that
    could leave 0..255 are skipped and listed in a compressed overflow map.

    Limits: less than 1 bit per pixel. Images with large pure white areas have little
    or no capacity, because a white pixel that is predicted correctly cannot be
    expanded. The first rows hold side information and carry no payload.

    Differences from the paper: the overflow map and the parameters are stored in the
    lowest bits of the first rows, whose original bits are embedded ahead of the
    payload. The map is compressed with a small context-based arithmetic coder.
    ``capacity`` already excludes all side information.

    Later methods by other authors, such as Sachnev et al. (2009), use pixels on both
    sides for prediction and sort them by local variance, which distorts less at the
    same payload. This class does neither.

    Reference:
        D. M. Thodi and J. J. Rodriguez, "Expansion embedding techniques for
        reversible watermarking", IEEE Transactions on Image Processing, vol. 16,
        no. 3, pp. 721-730, 2007.
    """

    # Lowest bits of the first pixels, where w is the bit length of the image size:
    #   threshold (8) | number of pixels scanned after the reserved rows (w)
    #   | size of the map in bits (w) | compressed map, padded
    # Bits carried by the prediction errors, in raster order:
    #   original lowest bits of all pixels used above | payload

    def _capacity(self, cover: Image) -> int:
        encoder = _Encoder(cover)
        candidates = encoder.candidates()
        if not candidates:
            return 0
        layout = encoder.layout(_roomiest(candidates), exact=True)
        return 0 if layout is None else max(0, layout.room)

    def _embed(self, cover: Image, payload: bytes) -> Image:
        encoder = _Encoder(cover)
        candidates = encoder.candidates()
        if not candidates:
            raise CapacityError("the image is too small for the side information")

        # Try the least distortion first. The estimates can be off by a few bits, so
        # end with the threshold that ``capacity`` is based on.
        needed = 8 * len(payload)
        thresholds = [c.threshold for c in candidates if c.room >= needed]
        for threshold in [*thresholds, _roomiest(candidates)]:
            layout = encoder.layout(threshold, exact=True)
            if layout is not None and layout.room >= needed:
                return self._embed_with(cover, payload, layout)
        raise CapacityError("the side information does not fit in the image")

    @staticmethod
    def _embed_with(cover: Image, payload: bytes, layout: _Layout) -> Image:
        threshold, top, location_map, errors, skipped, carriers, _ = layout
        reserved = _header_size(cover) + location_map.size
        content = np.concatenate(
            [
                cover.ravel()[:reserved] & 1,
                np.unpackbits(np.frombuffer(payload, dtype=np.uint8)),
            ]
        )
        positions = np.flatnonzero(carriers)[: content.size]
        end = int(positions[-1]) + 1

        change = np.where(errors < 0, -threshold, threshold)
        change[skipped] = 0
        change.ravel()[positions] = errors.ravel()[positions] + content
        change.ravel()[end:] = 0

        marked = cover.copy()
        marked[top:] = cover[top:] + change
        width = cover.size.bit_length()
        fields = np.concatenate(
            [
                to_bits(threshold, _THRESHOLD_BITS),
                to_bits(end, width),
                to_bits(location_map.size, width),
                location_map,
            ]
        )
        first = marked.reshape(-1)[:reserved]
        first[:] = (first & 0xFE) | fields
        return marked

    def _extract(self, marked: Image) -> tuple[bytes, Image]:
        rows, columns = marked.shape
        header = _header_size(marked)
        if marked.size < header:
            raise ExtractionError("the image is too small to hold a payload")
        lowest_bits = marked.ravel() & 1
        fields = np.split(
            lowest_bits[:header], [_THRESHOLD_BITS, (_THRESHOLD_BITS + header) // 2]
        )
        threshold, end, map_size = (to_int(field) for field in fields)
        reserved = header + map_size
        top = -(-reserved // columns)
        if not 1 <= threshold <= _LARGEST_THRESHOLD or top >= rows:
            raise ExtractionError("the header is not valid")
        shape = (rows - top, columns)
        if not 1 <= end <= shape[0] * shape[1]:
            raise ExtractionError("the header is not valid")

        skipped = np.zeros(shape, bool)
        if map_size:
            skipped = _bitmap.decode(lowest_bits[header:reserved], np.ones(shape, bool))
        active = ~skipped & (np.arange(skipped.size).reshape(shape) < end)
        pixels, carriers, bits = _restore(_with_context(marked, top), active, threshold)

        stream = bits[carriers]
        if stream.size < reserved or (stream.size - reserved) % 8:
            raise ExtractionError("the side information is not consistent")
        if pixels.min() < 0 or pixels.max() > 255:
            raise ExtractionError("the restored image is not valid")

        restored = marked.copy()
        restored[top:] = pixels
        first = restored.reshape(-1)[:reserved]
        first[:] = (first & 0xFE) | stream[:reserved]
        return np.packbits(stream[reserved:]).tobytes(), restored


def _restore(
    work: Integers, active: Bitmap, threshold: int
) -> tuple[Integers, Bitmap, Bits]:
    """Undo the embedding. ``work`` has one row of context above the active pixels.

    A prediction needs the restored left, upper and upper-left pixels. These lie on
    the two previous anti-diagonals, so each anti-diagonal is restored in one go.
    """
    rows, columns = active.shape
    carriers = np.zeros(active.shape, bool)
    bits = np.zeros(active.shape, np.uint8)
    for diagonal in range(rows + columns - 1):
        row = np.arange(max(0, diagonal - columns + 1), min(rows, diagonal + 1))
        column = diagonal - row
        above = work[row, column]  # ``work`` starts one row higher
        left = work[row + 1, column - 1]
        corner = work[row, column - 1]
        if column[-1] == 0:  # the first column has no left neighbours
            left[-1] = corner[-1] = above[-1]
        predicted = _predict(left, above, corner)

        value = work[row + 1, column]
        error = value - predicted
        use = active[row, column]
        inside = (error >= -2 * threshold) & (error < 2 * threshold)
        original = np.where(
            inside, error >> 1, error - np.where(error < 0, -threshold, threshold)
        )
        work[row + 1, column] = np.where(use, predicted + original, value)
        carriers[row, column] = use & inside
        bits[row, column] = error & 1
    return work[1:], carriers, bits
