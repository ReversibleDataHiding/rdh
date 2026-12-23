"""Cover images that every method is tested on."""

import numpy as np


def natural(low=0, high=255, center=120, spread=12, shape=(96, 128), seed=1):
    """A noisy gradient, clipped to a range: a bell-shaped histogram."""
    noise = np.random.default_rng(seed).normal(center, spread, shape)
    slope = np.linspace(-20, 20, shape[1])
    return np.clip(noise + slope, low, high).astype(np.uint8)


def every_value_used(peak):
    """No value is unused, so pixels at the minimum have to be recorded."""
    values = np.concatenate([np.arange(256).repeat(3), np.full(3000, peak)])
    values = np.random.default_rng(2).permutation(values.astype(np.uint8))
    return values.reshape(24, -1)


def rarest_next_to_peak(peak, rarest):
    """The rarest value adjoins the peak, where it would be ambiguous to use."""
    counts = np.full(256, 5)
    counts[peak], counts[rarest] = 3000, 1
    values = np.random.default_rng(3).permutation(np.arange(256).repeat(counts))
    values = np.concatenate([np.full(16, peak), values])  # keep it out of the header
    return values.astype(np.uint8).reshape(1, -1)


COVERS = {
    "natural": natural(),
    "smooth": natural(spread=2),
    "smooth dark": natural(center=12, spread=2),
    "smooth bright": natural(center=243, spread=2),
    "black": np.zeros((32, 32), np.uint8),
    "white": np.full((32, 32), 255, np.uint8),
    "black and white": np.tile(np.array([0, 255], np.uint8), (32, 32)),
    "clipped dark": natural(center=5),
    "clipped bright": natural(center=250),
    "peak 0, all used": every_value_used(0),
    "peak 1, all used": every_value_used(1),
    "peak 128, all used": every_value_used(128),
    "peak 254, all used": every_value_used(254),
    "peak 255, all used": every_value_used(255),
    "rarest above peak": rarest_next_to_peak(100, 101),
    "rarest below peak": rarest_next_to_peak(100, 99),
    "one row": np.full((1, 200), 7, np.uint8),
    "one column": np.full((200, 1), 7, np.uint8),
}
