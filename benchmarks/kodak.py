"""Benchmark a local copy of the 24 Kodak PNGs, without redistributing photos."""

import argparse
import csv
import hashlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from measure import METHODS, RATES, payload, sizes
from PIL import Image

import rdh

MANIFEST = Path(__file__).with_name("kodak.sha256")
FIELDS = (
    "image",
    "pixels_sha256",
    "method",
    "capacity_bits",
    "target_bpp",
    "requested_bits",
    "fits",
    "actual_bpp",
    "psnr_db",
    "ssim",
    "max_change",
    "changed_pct",
    "rdh",
)


def read_image(item):
    path, digest = item
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Checksum mismatch for {path.name}")
    with Image.open(path) as image:
        return np.array(image.convert("L"))


def measure(item):
    cover = read_image(item)
    digest = hashlib.sha256(cover.tobytes()).hexdigest()
    rows = []
    for method in METHODS:
        capacity = method.capacity(cover)
        for rate, size in zip(RATES, sizes(cover, RATES), strict=True):
            fits = 8 * size <= capacity
            row = [
                item[0].stem,
                digest,
                type(method).__name__,
                capacity,
                rate,
                8 * size,
                int(fits),
            ]
            if not fits:
                rows.append(row + [""] * 5 + [rdh.__version__])
                continue
            data = payload(size)
            marked = method.embed(cover, data)
            decoded, restored = method.extract(marked)
            if data != decoded or not np.array_equal(cover, restored):
                raise RuntimeError(f"Recovery failed for {row}")
            change = np.abs(marked.astype(np.int16) - cover)
            rows.append(
                row
                + [
                    f"{8 * size / cover.size:.9f}",
                    f"{rdh.metrics.psnr(cover, marked):.6f}",
                    f"{rdh.metrics.ssim(cover, marked):.8f}",
                    int(change.max()),
                    f"{100 * np.count_nonzero(change) / cover.size:.6f}",
                    rdh.__version__,
                ]
            )
    return rows


def inputs(folder):
    entries = [line.split() for line in MANIFEST.read_text().splitlines()]
    if [name for _, name in entries] != [f"kodim{i:02d}.png" for i in range(1, 25)]:
        raise ValueError("Expected the 24 Kodak files in order")
    return [(folder / name, digest) for digest, name in entries]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--output", type=Path, default=Path("kodak.csv"))
    args = parser.parse_args()
    items = inputs(args.folder)
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        groups = list(pool.map(measure, items))
    with args.output.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp, lineterminator="\n")
        writer.writerow(FIELDS)
        for group in groups:
            writer.writerows(group)


if __name__ == "__main__":
    main()
