"""Room for side information in the lowest bits of the first rows of an image."""

from collections.abc import Callable

import numpy as np

from rdh.methods._bits import Bits


def reserve_rows(
    shape: tuple[int, int], header: int, build_map: Callable[[int], Bits]
) -> tuple[int, Bits] | None:
    """Find how many rows the header and a map need.

    ``build_map(top)`` returns the map when the first ``top`` rows are reserved.
    Returns that number of rows and the map, or None if no other rows would be left.

    The map is padded if it does not reach the last reserved row, so that the number
    of rows follows from its size.
    """
    rows, columns = shape
    top = -(-header // columns)
    while top < rows:
        content = build_map(top)
        needed = -(-(header + content.size) // columns)
        if needed <= top:
            shortest = max(0, (top - 1) * columns + 1 - header)
            return top, np.pad(content, (0, max(0, shortest - content.size)))
        top = needed
    return None
