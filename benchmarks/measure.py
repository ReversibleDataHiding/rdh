"""Measure default methods on one grayscale image or regenerate the benchmark suite."""

import argparse
import csv
import hashlib
import math
from pathlib import Path

import numpy as np
import PIL

import rdh

ROOT = Path(__file__).resolve().parents[1]
BOAT = "6bc7319b1e3b44ce0b2a571ac39a28bac94437d812057d1afb2cf78ea3a9a35f"
METHODS = (
    rdh.HistogramShifting(),
    rdh.DifferenceExpansion(),
    rdh.PredictionErrorExpansion(),
    rdh.PixelValueOrdering(),
)
RATES = (0.01, 0.05, 0.1, 0.2, 0.4)


def payload(size):
    """Reuse the same prefix for every method, image and ordering of rates."""
    return np.random.Generator(np.random.PCG64(0)).bytes(size)


def score(method, cover, size):
    data = payload(size)
    marked = method.embed(cover, data)
    extracted, restored = method.extract(marked)
    if extracted != data or not np.array_equal(restored, cover):
        raise RuntimeError(f"{type(method).__name__} failed at {size} bytes")
    return rdh.metrics.psnr(cover, marked)


def sizes(cover, rates):
    if any(not math.isfinite(rate) or rate <= 0 or rate > 8 for rate in rates):
        raise ValueError("Rates must be finite and in (0, 8] bits per pixel")
    result = [round(rate * cover.size / 8) for rate in rates]
    if 0 in result:
        raise ValueError("A requested payload rounds to zero bytes")
    return result


def table(cover, rates):
    counts = sizes(cover, rates)
    columns = [f"{rate:g} bpp" for rate in rates]
    print(f"| Method | Capacity (bits) | {' | '.join(columns)} |")
    print("| --- |" + " --- |" * (len(rates) + 1))
    for method in METHODS:
        capacity = method.capacity(cover)
        cells = [
            f"{score(method, cover, n):.2f} dB" if 8 * n <= capacity else "–"
            for n in counts
        ]
        print(f"| `{type(method).__name__}` | {capacity} | {' | '.join(cells)} |")


def suite(boat):
    """The two synthetic controls are specified entirely by integer arithmetic."""
    if hashlib.sha256(boat.read_bytes()).hexdigest() != BOAT:
        raise ValueError("Expected the unmodified USC-SIPI boat.512 TIFF")
    y, x = np.indices((256, 256))
    return {
        "Boat": rdh.io.read(boat),
        "Hills": rdh.io.read(ROOT / "docs/demo/sample.png"),
        "Ramp": ((x + y) // 2).astype(np.uint8),
        "Tiles": (32 + 192 * ((x // 16 + y // 16) % 2)).astype(np.uint8),
    }


def write_results(images, output):
    fields = [
        "image",
        "width",
        "height",
        "pixels_sha256",
        "method",
        "capacity_bits",
        "payload_bits",
        "bpp",
        "psnr_db",
        "rdh",
        "numpy",
        "pillow",
    ]
    rows = []
    for name, cover in images.items():
        digest = hashlib.sha256(cover.tobytes()).hexdigest()
        for method in METHODS:
            capacity = method.capacity(cover)
            counts = set(sizes(cover, RATES)) | {capacity // 8}
            if name == "Boat":
                counts.update([625, 1250, 2500])  # 5,000, 10,000 and 20,000 bits
            for n in sorted(counts):
                if 8 * n > capacity:
                    continue
                rows.append(
                    [
                        name,
                        *cover.shape[::-1],
                        digest,
                        type(method).__name__,
                        capacity,
                        8 * n,
                        f"{8 * n / cover.size:.9f}",
                        f"{score(method, cover, n):.6f}" if n else "",
                        rdh.__version__,
                        np.__version__,
                        PIL.__version__,
                    ]
                )
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("rates", nargs="*", type=float)
    parser.add_argument(
        "--suite",
        type=Path,
        metavar="CSV",
        help="Use the original Boat TIFF and write the full suite",
    )
    args = parser.parse_args()
    if args.suite:
        if args.rates:
            parser.error("The suite uses fixed rates")
        if args.image.resolve() == args.suite.resolve():
            parser.error("Choose a separate CSV output file")
        write_results(suite(args.image), args.suite)
    else:
        cover = rdh.io.read(args.image)
        print(f"Pixels SHA-256: {hashlib.sha256(cover.tobytes()).hexdigest()}")
        print(
            f"{cover.shape[1]} × {cover.shape[0]}, rdh {rdh.__version__}, "
            f"NumPy {np.__version__}, Pillow {PIL.__version__}\n"
        )
        table(cover, args.rates or RATES)


if __name__ == "__main__":
    main()
