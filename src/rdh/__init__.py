"""Reversible data hiding for 8-bit grayscale images."""

from importlib.metadata import version as _version

from rdh import io
from rdh.errors import CapacityError, ExtractionError, RDHError
from rdh.methods import HistogramShifting, ReversibleMethod

__version__ = _version("rdh")

__all__ = [
    "CapacityError",
    "ExtractionError",
    "HistogramShifting",
    "RDHError",
    "ReversibleMethod",
    "__version__",
    "io",
]
