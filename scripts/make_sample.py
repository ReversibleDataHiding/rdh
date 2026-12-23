"""Draw the sample image of the browser demo: hills in mist, with sensor noise.

It is generated, so nobody else holds rights to it.
"""

from pathlib import Path

import numpy as np

import rdh

HEIGHT, WIDTH = 384, 512


def ridge(random: np.random.Generator, roughness: float) -> np.ndarray:
    """Return a random skyline with values around 0."""
    x = np.arange(WIDTH) / WIDTH
    line = np.zeros(WIDTH)
    for octave in range(1, 8):
        phase, height = random.uniform(0, 2 * np.pi), random.normal(0, 1)
        line += (
            height
            * np.sin(2 * np.pi * 2**octave * x * 0.6 + phase)
            / (2 ** (octave * roughness))
        )
    return line


def main() -> None:
    random = np.random.default_rng(12)
    y, x = np.mgrid[:HEIGHT, :WIDTH]
    image = (
        205 - 40 * y / HEIGHT + 25 * np.exp(-((x - 370) ** 2 + (y - 80) ** 2) / 9000)
    )
    image[(x - 370) ** 2 + (y - 80) ** 2 < 26**2] = 244
    for layer in range(5):
        top = 130 + 48 * layer + (20 + 5 * layer) * ridge(random, 1.05)
        depth = y - top
        shade = 160 - 29 * layer
        texture = random.normal(0, 0.8 + 1.1 * layer, image.shape)
        mist = 34 * np.clip(depth / 90, 0, 1)
        image = np.where(depth > 0, shade + mist + texture, image)
    image += random.normal(0, 0.9, image.shape)
    path = Path(__file__).parent.parent / "docs" / "demo" / "sample.png"
    rdh.io.write(path, np.clip(np.round(image), 1, 254).astype(np.uint8))


if __name__ == "__main__":
    main()
