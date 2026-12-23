"""Exceptions raised by the library."""


class RDHError(Exception):
    """Base class for all errors specific to this library."""


class CapacityError(RDHError, ValueError):
    """The payload, or the side information it needs, does not fit in the image."""


class ExtractionError(RDHError, ValueError):
    """The image does not contain a readable payload for this method."""
