"""Pixel-value ordering (Li, Li, Li and Yang, 2013)."""

from bisect import bisect_left
from itertools import product
from typing import NamedTuple

import numpy as np
from numpy.typing import NDArray

from rdh.errors import CapacityError, ExtractionError
from rdh.methods import _bitmap
from rdh.methods._base import Image, ReversibleMethod
from rdh.methods._bitmap import Bitmap
from rdh.methods._bits import Bits, to_bits, to_int
from rdh.methods._reserved import reserve_rows

Integers = NDArray[np.int64]
Block = tuple[int, int]

_SIDES = range(2, 6)
_ALL_BLOCKS: tuple[Block, ...] = tuple(product(_SIDES, _SIDES))
_SIDE_BITS = 2
_NOISE_BITS = 8
_NOISIEST = 255


class _Blocks(NamedTuple):
    """The blocks below the reserved rows, each with its pixels sorted by value."""

    order: Integers  # positions in the flattened image, one row per block
    values: Integers
    gaps: Integers  # maximum to second maximum, and second minimum to minimum
    noise: Integers  # second maximum minus second minimum
    grid: tuple[int, int]


def _split(image: Image, block: Block, top: int) -> _Blocks:
    height, width = block
    rows, columns = image.shape
    grid = (rows - top) // height, columns // width
    index = np.arange(rows * columns).reshape(rows, columns)
    index = index[top : top + grid[0] * height, : grid[1] * width]
    index = index.reshape(grid[0], height, grid[1], width).swapaxes(1, 2)
    index = index.reshape(-1, height * width)
    values = image.ravel()[index].astype(np.int64)
    rank = np.argsort(values, axis=1, kind="stable")
    values = np.take_along_axis(values, rank, axis=1)
    gaps = np.stack(
        [values[:, -1] - values[:, -2], values[:, 1] - values[:, 0]], axis=1
    )
    return _Blocks(
        np.take_along_axis(index, rank, axis=1),
        values,
        gaps,
        values[:, -2] - values[:, 1],
        grid,
    )


def _widen(image: Image, blocks: _Blocks, change: Integers) -> None:
    """Raise each maximum and lower each minimum in place."""
    flat = image.reshape(-1)
    flat[blocks.order[:, -1]] = blocks.values[:, -1] + change[:, 0]
    flat[blocks.order[:, 0]] = blocks.values[:, 0] - change[:, 1]


def _header_size(image: Image) -> int:
    return 2 * _SIDE_BITS + _NOISE_BITS + 2 * image.size.bit_length()


class _Layout(NamedTuple):
    """Where everything goes for one block size and noise limit."""

    block: Block
    noise_limit: int
    top: int  # rows above this one hold side information in their lowest bits
    location_map: Bits  # including padding
    usable: Bitmap  # blocks that take part in the embedding
    room: int  # payload bits, negative if the side information does not fit


class _Encoder:
    """Everything about one cover image that does not depend on the payload."""

    def __init__(self, cover: Image) -> None:
        self.cover = cover
        self.header = _header_size(cover)
        self.blocks: dict[tuple[Block, int], _Blocks] = {}

    def split(self, block: Block, top: int) -> _Blocks:
        if (block, top) not in self.blocks:
            self.blocks[block, top] = _split(self.cover, block, top)
        return self.blocks[block, top]

    def layout(self, block: Block, noise_limit: int, *, exact: bool) -> _Layout | None:
        """Return the layout, or None if no rows are left for the payload.

        If not ``exact``, the map is slightly too long and has no useful content.
        """

        def classify(top: int) -> tuple[Bitmap, Bitmap]:
            blocks = self.split(block, top)
            smooth = blocks.noise <= noise_limit
            full = (blocks.values[:, -1] == 255) | (blocks.values[:, 0] == 0)
            return smooth, smooth & full

        def build_map(top: int) -> Bits:
            smooth, skipped = classify(top)
            if not skipped.any():
                return np.zeros(0, np.uint8)
            grid = self.split(block, top).grid
            bitmap, mask = skipped.reshape(grid), smooth.reshape(grid)
            if exact:
                return _bitmap.encode(bitmap, mask)
            return np.zeros(int(_bitmap.estimate_size(bitmap, mask)) + 5, np.uint8)

        reserved = reserve_rows(self.cover.shape, self.header, build_map)
        if reserved is None:
            return None
        top, location_map = reserved
        smooth, skipped = classify(top)
        usable = smooth & ~skipped
        carriers = np.count_nonzero(self.split(block, top).gaps[usable] == 1)
        room = int(carriers) - self.header - location_map.size
        return _Layout(block, noise_limit, top, location_map, usable, room)

    def positions(self, layout: _Layout, count: int) -> tuple[Integers, int]:
        """Return the first ``count`` gaps that carry bits, and where they end."""
        gaps = self.split(layout.block, layout.top).gaps
        carriers = np.flatnonzero((gaps == 1) & layout.usable[:, None])[:count]
        return carriers, int(carriers[-1]) + 1

    def distortion(self, layout: _Layout, payload_bits: int) -> float:
        """Return the expected squared error of embedding this many bits."""
        count = self.header + layout.location_map.size + payload_bits
        _, end = self.positions(layout, count)
        gaps = self.split(layout.block, layout.top).gaps
        shifted = ((gaps > 1) & layout.usable[:, None]).ravel()[:end]
        return float(np.count_nonzero(shifted)) + count / 2

    def smoothest(self, block: Block, needed: int) -> _Layout | None:
        """Return an approximate layout with a low noise limit and enough room."""

        def room(noise_limit: int) -> int:
            layout = self.layout(block, noise_limit, exact=False)
            return -self.cover.size if layout is None else layout.room

        limit = bisect_left(range(_NOISIEST), needed, key=room)
        layout = self.layout(block, limit, exact=False)
        return None if layout is None or layout.room < needed else layout


class PixelValueOrdering(ReversibleMethod):
    """Pixel-value ordering with prediction-error expansion.

    The image is divided into blocks and the pixels of each block are sorted. The
    second largest value predicts the largest, and the second smallest predicts the
    smallest. If such a pair differs by exactly 1, the outer pixel carries one bit by
    moving outwards or not. If it differs by more, the outer pixel moves outwards by
    1 to make room. Equal pairs do not change.

    Blocks whose inner values spread too much are left alone, and so is everything
    after the end of the payload. No pixel changes by more than one grey level, so
    the PSNR is always at least 48.13 dB and usually much higher.

    Args:
        block: height and width of the blocks, each from 2 to 5. By default, ``embed``
            prefers low estimated distortion. ``capacity`` gives the net bit budget
            for a layout selected at the maximum noise limit. It does not search
            every threshold for a global optimum. ``extract`` reads the block
            size from the image.

    Limits: at most two bits per block, so the capacity is low. Perfectly flat areas
    hold nothing, because their pixels do not differ, so artificial images may have no
    capacity. Blocks that contain 0 or 255 are skipped. The first rows hold side
    information and carry no payload.

    Differences from the paper: the parameters and the map of skipped blocks are
    stored in the lowest bits of the first rows, whose original bits are embedded
    ahead of the payload. The map is compressed with a small context-based arithmetic
    coder. ``capacity`` already excludes all side information.

    Reference:
        X. Li, J. Li, B. Li and B. Yang, "High-fidelity reversible data hiding scheme
        based on pixel-value-ordering and prediction-error expansion", Signal
        Processing, vol. 93, no. 1, pp. 198-205, 2013.
    """

    # Lowest bits of the first pixels, where w is the bit length of the image size:
    #   block height and width minus 2 (2 each) | noise limit (8)
    #   | number of gaps scanned (w) | size of the map in bits (w)
    #   | compressed map, padded
    # Bits carried by the gaps, block by block, the maximum before the minimum:
    #   original lowest bits of all pixels used above | payload
    # The second largest and smallest values never change, so ``extract`` finds the
    # same order and noise level.

    def __init__(self, block: Block | None = None) -> None:
        if block is not None:
            block = tuple(block)
            if block not in _ALL_BLOCKS:
                raise ValueError("block must be a height and a width from 2 to 5")
        self.block = block

    def __repr__(self) -> str:
        return f"PixelValueOrdering(block={self.block})"

    def _roomiest(self, encoder: _Encoder) -> _Layout | None:
        """Return the exact layout that ``capacity`` is based on."""
        sizes = _ALL_BLOCKS if self.block is None else (self.block,)
        layouts = [encoder.layout(size, _NOISIEST, exact=False) for size in sizes]
        known = [layout for layout in layouts if layout is not None]
        if not known:
            return None
        best = max(known, key=lambda layout: layout.room)
        return encoder.layout(best.block, _NOISIEST, exact=True)

    def _capacity(self, cover: Image) -> int:
        layout = self._roomiest(_Encoder(cover))
        return 0 if layout is None else max(0, layout.room)

    def _embed(self, cover: Image, payload: bytes) -> Image:
        encoder = _Encoder(cover)
        needed = 8 * len(payload)
        sizes = _ALL_BLOCKS if self.block is None else (self.block,)
        layouts = [encoder.smoothest(size, needed) for size in sizes]
        choices = sorted(
            (layout for layout in layouts if layout is not None),
            key=lambda layout: encoder.distortion(layout, needed),
        )
        for choice in choices:
            layout = encoder.layout(choice.block, choice.noise_limit, exact=True)
            if layout is not None and layout.room >= needed:
                return self._embed_with(encoder, payload, layout)

        layout = self._roomiest(encoder)
        if layout is None or layout.room < needed:
            raise CapacityError("the side information does not fit in the image")
        return self._embed_with(encoder, payload, layout)

    @staticmethod
    def _embed_with(encoder: _Encoder, payload: bytes, layout: _Layout) -> Image:
        cover, location_map = encoder.cover, layout.location_map
        reserved = encoder.header + location_map.size
        content = np.concatenate(
            [
                cover.ravel()[:reserved] & 1,
                np.unpackbits(np.frombuffer(payload, dtype=np.uint8)),
            ]
        )
        blocks = encoder.split(layout.block, layout.top)
        carriers, end = encoder.positions(layout, content.size)
        change = ((blocks.gaps > 1) & layout.usable[:, None]).astype(np.int64)
        change.ravel()[end:] = 0
        change.ravel()[carriers] = content

        marked = cover.copy()
        _widen(marked, blocks, change)
        width = cover.size.bit_length()
        fields = np.concatenate(
            [
                *(to_bits(side - _SIDES[0], _SIDE_BITS) for side in layout.block),
                to_bits(layout.noise_limit, _NOISE_BITS),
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
        widths = [_SIDE_BITS, _SIDE_BITS, _NOISE_BITS, marked.size.bit_length()]
        height, width, noise_limit, end, map_size = (
            to_int(field) for field in np.split(lowest_bits[:header], np.cumsum(widths))
        )
        reserved = header + map_size
        top = -(-reserved // columns)
        if top >= rows:
            raise ExtractionError("the header is not valid")
        blocks = _split(marked, (height + _SIDES[0], width + _SIDES[0]), top)
        if not 1 <= end <= blocks.gaps.size:
            raise ExtractionError("the header is not valid")

        usable = blocks.noise <= noise_limit
        if map_size:
            skipped = _bitmap.decode(
                lowest_bits[header:reserved], usable.reshape(blocks.grid)
            )
            usable &= ~skipped.ravel()
        active = np.arange(blocks.gaps.size).reshape(blocks.gaps.shape) < end
        active &= usable[:, None]
        stream = blocks.gaps[active & ((blocks.gaps == 1) | (blocks.gaps == 2))] - 1
        if stream.size < reserved or (stream.size - reserved) % 8:
            raise ExtractionError("the side information is not consistent")

        restored = marked.copy()
        _widen(restored, blocks, -(active & (blocks.gaps > 1)).astype(np.int64))
        first = restored.reshape(-1)[:reserved]
        first[:] = (first & 0xFE) | stream[:reserved].astype(np.uint8)
        payload = np.packbits(stream[reserved:].astype(np.uint8)).tobytes()
        return payload, restored
