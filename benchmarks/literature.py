"""Audit the Boat histogram and measure historical grayscale benchmark points.

Run from the checkout with the two local files described in the benchmark page.
No image data is printed or uploaded.
"""

import argparse
import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
from measure import BOAT, score

import rdh

GRAY = "75824cab02dcd70035a61fe0d66f9459742a135ef79bbc022d8e5ecd12bc9efc"


def read_checked(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected input checksum for {path.name}")
    return rdh.io.read(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boat", type=Path)
    parser.add_argument("gray", type=Path)
    args = parser.parse_args()
    boat = read_checked(args.boat, BOAT)
    gray = read_checked(args.gray, GRAY)

    for name, cover in (("Boat", boat), ("Lena", gray)):
        counts = np.bincount(cover.ravel(), minlength=256)
        peaks = np.argsort(counts)[-2:][::-1]
        print(name, [(int(p), int(counts[p])) for p in peaks], file=sys.stderr)

    # Tian Table II, up to the end of the first layer.
    tian = [
        (39566, 44.20),
        (63676, 42.86),
        (84066, 41.55),
        (101089, 40.06),
        (120619, 37.66),
    ]
    experiments = [
        ("Tian II", rdh.DifferenceExpansion(), tian, "horizontal"),
        ("Tian II", rdh.DifferenceExpansion(), tian, "vertical"),
        (
            "Khan Fig 12",
            rdh.PredictionErrorExpansion(),
            [(0.4 * gray.size, 37.01)],
            "default",
        ),
        (
            "PVO Tables 2-3",
            rdh.PixelValueOrdering(),
            [(10000, 60.34), (20000, 56.20)],
            "default",
        ),
    ]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "reference",
            "method",
            "pairing",
            "target_bits",
            "payload_bits",
            "published_db",
            "measured_db",
            "delta_db",
        ]
    )
    for reference, method, points, pairing in experiments:
        cover = gray.T.copy() if pairing == "vertical" else gray
        for bits, published in points:
            size = round(bits / 8)
            measured = score(method, cover, size)
            writer.writerow(
                [
                    reference,
                    type(method).__name__,
                    pairing,
                    bits,
                    size * 8,
                    f"{published:.2f}",
                    f"{measured:.6f}",
                    f"{measured - published:+.6f}",
                ]
            )


if __name__ == "__main__":
    main()
