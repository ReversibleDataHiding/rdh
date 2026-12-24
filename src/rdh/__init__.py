"""Reversible data hiding for 8-bit grayscale images."""

from importlib.metadata import version as _version

from rdh import io, metrics
from rdh.errors import CapacityError, ExtractionError, RDHError
from rdh.methods import (
    DifferenceExpansion,
    HistogramShifting,
    PixelValueOrdering,
    PredictionErrorExpansion,
    ReversibleMethod,
)

__version__ = _version("rdh")

__all__ = [
    "CapacityError",
    "DifferenceExpansion",
    "ExtractionError",
    "HistogramShifting",
    "PixelValueOrdering",
    "PredictionErrorExpansion",
    "RDHError",
    "ReversibleMethod",
    "__version__",
    "io",
    "metrics",
]
