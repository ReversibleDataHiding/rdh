"""Measures of distortion and payload size."""

from math import inf, log10

import numpy as np
from numpy.typing import NDArray

Image = NDArray[np.uint8]


def _check_pair(cover: Image, marked: Image) -> None:
    for image in (cover, marked):
        if not isinstance(image, np.ndarray) or image.dtype != np.uint8:
            raise TypeError("images must be NumPy arrays of dtype uint8")
        if image.ndim != 2 or image.size == 0:
            raise ValueError("images must be 2-D grayscale and not empty")
    if cover.shape != marked.shape:
        raise ValueError(f"images differ in shape: {cover.shape} and {marked.shape}")


def psnr(cover: Image, marked: Image) -> float:
    """Return the peak signal-to-noise ratio in dB, for a peak value of 255.

    The result is infinite if the images are identical.
    """
    _check_pair(cover, marked)
    difference = cover.astype(np.int64) - marked
    squared = int(np.sum(difference * difference))
    return inf if squared == 0 else 10 * log10(255**2 * cover.size / squared)


def ssim(cover: Image, marked: Image) -> float:
    """Return the mean structural similarity index, which is 1 for identical images.

    Uses the settings of Wang et al. (2004): an 11 by 11 Gaussian window with a
    standard deviation of 1.5, K1 = 0.01 and K2 = 0.03. Papers often use other
    settings, so compare values only if they were computed in the same way.

    Needs scikit-image: ``pip install rdh[ssim]``.

    Reference:
        Z. Wang, A. C. Bovik, H. R. Sheikh and E. P. Simoncelli, "Image quality
        assessment: from error visibility to structural similarity", IEEE
        Transactions on Image Processing, vol. 13, no. 4, pp. 600-612, 2004.
    """
    _check_pair(cover, marked)
    if min(cover.shape) < 11:
        raise ValueError("SSIM needs images of at least 11 by 11 pixels")
    try:
        from skimage.metrics import structural_similarity
    except ImportError as error:
        raise ImportError(
            "SSIM needs scikit-image; install it with: pip install rdh[ssim]"
        ) from error
    return float(
        structural_similarity(
            cover,
            marked,
            data_range=255,
            gaussian_weights=True,
            sigma=1.5,
            use_sample_covariance=False,
        )
    )


def bits_per_pixel(bits: int, image: Image) -> float:
    """Return a payload size or capacity in bits divided by the number of pixels.

    For a payload of bytes, pass ``8 * len(payload)``.
    """
    if image.size == 0:
        raise ValueError("image must contain at least one pixel")
    return bits / image.size
