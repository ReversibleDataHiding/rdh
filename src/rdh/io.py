"""Reading and writing 8-bit grayscale images in lossless formats."""

from os import PathLike
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from PIL import Image as _PILImage

_FORMATS = {".png": "PNG", ".tif": "TIFF", ".tiff": "TIFF", ".bmp": "BMP"}


def read(path: str | PathLike[str]) -> NDArray[np.uint8]:
    """Read a PNG, TIFF or BMP file as a 2-D ``uint8`` array.

    Images that are not 8-bit grayscale are rejected instead of being converted,
    because a silent conversion would break exact recovery.
    """
    with _PILImage.open(path, formats=sorted(set(_FORMATS.values()))) as image:
        if image.mode != "L":
            raise ValueError(
                f"{path} is not an 8-bit grayscale image (Pillow mode {image.mode})"
            )
        return np.array(image, dtype=np.uint8)


def write(path: str | PathLike[str], image: NDArray[np.uint8]) -> None:
    """Write a 2-D ``uint8`` array to a PNG, TIFF or BMP file.

    The format follows the file extension.
    """
    suffix = Path(path).suffix.lower()
    if suffix not in _FORMATS:
        raise ValueError(
            f"unsupported extension {suffix!r}; use one of {', '.join(_FORMATS)}"
        )
    if not isinstance(image, np.ndarray):
        raise TypeError("image must be a NumPy array")
    if image.dtype != np.uint8 or image.ndim != 2:
        raise ValueError("image must be a 2-D uint8 array")
    if not image.size:
        raise ValueError("image must contain at least one pixel")
    _PILImage.fromarray(image).save(path, format=_FORMATS[suffix])
