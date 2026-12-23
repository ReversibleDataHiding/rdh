"""Print capacity and distortion of every method on one image, as Markdown.

Usage: python benchmarks/measure.py IMAGE [BITS_PER_PIXEL ...]

The image must be an 8-bit grayscale PNG, TIFF or BMP file. No test images are
included, because the rights to several classic ones are unclear.
"""

import sys

import numpy as np

import rdh

METHODS = (
    rdh.HistogramShifting(),
    rdh.DifferenceExpansion(),
    rdh.PredictionErrorExpansion(),
    rdh.PixelValueOrdering(),
)


def main() -> None:
    cover = rdh.io.read(sys.argv[1])
    rates = [float(rate) for rate in sys.argv[2:]] or [0.01, 0.05, 0.1, 0.2, 0.4]
    random = np.random.default_rng(0)
    columns = [f"{rate} bpp" for rate in rates]
    print(f"| Method | Capacity | {' | '.join(columns)} |")
    print("| --- |" + " --- |" * (len(rates) + 1))
    for method in METHODS:
        capacity = method.capacity(cover)
        cells = [f"{rdh.metrics.bits_per_pixel(capacity, cover):.3f} bpp"]
        for rate in rates:
            size = round(rate * cover.size / 8)
            if 8 * size > capacity:
                cells.append("–")
                continue
            payload = random.bytes(size)
            marked = method.embed(cover, payload)
            extracted, restored = method.extract(marked)
            if extracted != payload or not np.array_equal(restored, cover):
                raise SystemExit(f"{type(method).__name__} failed to recover the image")
            cells.append(f"{rdh.metrics.psnr(cover, marked):.2f} dB")
        print(f"| `{type(method).__name__}` | {' | '.join(cells)} |")


if __name__ == "__main__":
    main()
