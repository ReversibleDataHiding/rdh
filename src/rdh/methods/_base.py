"""The interface shared by every algorithm."""

from abc import ABC, abstractmethod

import numpy as np
from numpy.typing import NDArray

from rdh.errors import CapacityError

Image = NDArray[np.uint8]


def _check_image(image: Image) -> None:
    if not isinstance(image, np.ndarray):
        raise TypeError(f"image must be a NumPy array, not {type(image).__name__}")
    if image.dtype != np.uint8:
        raise TypeError(f"image must have dtype uint8, not {image.dtype}")
    if image.ndim != 2:
        raise ValueError(f"image must be 2-D grayscale, got {image.ndim} dimension(s)")
    if image.size == 0:
        raise ValueError("image must contain at least one pixel")


class ReversibleMethod(ABC):
    """Base class for reversible data hiding algorithms.

    Subclasses implement ``_capacity``, ``_embed`` and ``_extract``. The public
    methods validate their arguments first, so subclasses can rely on receiving a
    non-empty 2-D ``uint8`` array and a payload no larger than the capacity.

    Subclasses must not modify the arrays they are given.
    """

    def capacity(self, cover: Image) -> int:
        """Return the largest payload that fits in ``cover``, in bits.

        This is the usable size: the header and any other side information have
        already been subtracted. Payloads are whole bytes, so at most
        ``capacity(cover) // 8`` bytes can be embedded.

        The result is 0 when nothing fits. ``embed`` may then reject even an
        empty payload, because the header may not fit either.
        """
        _check_image(cover)
        return self._capacity(cover)

    def embed(self, cover: Image, payload: bytes) -> Image:
        """Return a copy of ``cover`` that carries ``payload``.

        Raises:
            CapacityError: the payload or its side information does not fit.
        """
        _check_image(cover)
        if not isinstance(payload, bytes):
            raise TypeError(f"payload must be bytes, not {type(payload).__name__}")
        needed, available = 8 * len(payload), self._capacity(cover)
        if needed > available:
            raise CapacityError(
                f"payload needs {needed} bits but the image can hold {available}"
            )
        return self._embed(cover, payload)

    def extract(self, marked: Image) -> tuple[bytes, Image]:
        """Return the payload and the restored cover image.

        Raises:
            ExtractionError: no readable payload was found. Not every unmarked or
                altered image can be recognised, so the absence of this error does
                not prove that the result is genuine.
        """
        _check_image(marked)
        return self._extract(marked)

    @abstractmethod
    def _capacity(self, cover: Image) -> int: ...

    @abstractmethod
    def _embed(self, cover: Image, payload: bytes) -> Image: ...

    @abstractmethod
    def _extract(self, marked: Image) -> tuple[bytes, Image]: ...
