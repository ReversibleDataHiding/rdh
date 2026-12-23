"""Round-trip checks that any reversible method must pass.

The functions raise ``AssertionError`` on failure and need no test framework.
"""

import numpy as np
from numpy.typing import NDArray

from rdh.errors import CapacityError
from rdh.methods import ReversibleMethod

__all__ = ["check_method", "check_round_trip"]


def _require(condition: bool, message: str) -> None:
    # A plain assert statement would be skipped under ``python -O``.
    if not condition:
        raise AssertionError(message)


def check_round_trip(
    method: ReversibleMethod, cover: NDArray[np.uint8], payload: bytes
) -> NDArray[np.uint8]:
    """Embed and extract ``payload``, check exact recovery, return the marked image."""
    original = cover.copy()
    marked = method.embed(cover, payload)
    _require(np.array_equal(cover, original), "embed modified the cover image")
    _require(
        marked.dtype == np.uint8 and marked.shape == cover.shape,
        f"marked image is {marked.dtype} {marked.shape}, expected uint8 {cover.shape}",
    )

    marked_before = marked.copy()
    extracted, restored = method.extract(marked)
    _require(np.array_equal(marked, marked_before), "extract modified the marked image")
    _require(extracted == payload, "extracted payload differs from the original")
    _require(
        restored.dtype == np.uint8 and restored.shape == original.shape,
        f"restored image is {restored.dtype} {restored.shape}, "
        f"expected uint8 {original.shape}",
    )
    wrong = int(np.count_nonzero(restored != original))
    _require(wrong == 0, f"restored image differs from the cover at {wrong} pixel(s)")
    return marked


def check_method(
    method: ReversibleMethod, cover: NDArray[np.uint8], *, seed: int = 0
) -> None:
    """Check ``method`` on one image at every payload size that matters.

    Covers an empty payload, one byte, half capacity, full capacity, and one byte
    more than capacity, which must raise ``CapacityError``. If the capacity is 0,
    the empty payload may also raise ``CapacityError``.
    """
    capacity = method.capacity(cover)
    _require(capacity >= 0, f"capacity is negative: {capacity}")
    limit = capacity // 8
    rng = np.random.default_rng(seed)

    for size in sorted({0, min(1, limit), limit // 2, limit}):
        try:
            check_round_trip(method, cover, rng.bytes(size))
        except CapacityError as error:
            if capacity > 0:
                raise AssertionError(
                    f"{size} byte(s) rejected although capacity is {capacity} bits"
                ) from error

    try:
        method.embed(cover, rng.bytes(limit + 1))
    except CapacityError:
        return
    raise AssertionError("a payload above capacity did not raise CapacityError")
