"""A trivial reversible method, used only to test the shared tooling.

It stores bits in the least significant bit of images whose pixels are all even, so
restoring the cover means clearing those bits. Other images have no capacity.
"""

import numpy as np

from rdh import CapacityError, ExtractionError, ReversibleMethod

HEADER_BITS = 32


class EvenLSB(ReversibleMethod):
    def _capacity(self, cover):
        if np.any(cover & 1):
            return 0
        return max(0, cover.size - HEADER_BITS)

    def _embed(self, cover, payload):
        if np.any(cover & 1) or cover.size < HEADER_BITS:
            raise CapacityError("no room for the header")
        data = len(payload).to_bytes(HEADER_BITS // 8, "big") + payload
        bits = np.unpackbits(np.frombuffer(data, dtype=np.uint8))
        marked = cover.flatten()
        marked[: bits.size] |= bits
        return marked.reshape(cover.shape)

    def _extract(self, marked):
        bits = marked.ravel() & 1
        if bits.size < HEADER_BITS:
            raise ExtractionError("image is too small to hold a header")
        size = int.from_bytes(np.packbits(bits[:HEADER_BITS]).tobytes(), "big")
        end = HEADER_BITS + 8 * size
        if end > bits.size:
            raise ExtractionError("header is not valid")
        return np.packbits(bits[HEADER_BITS:end]).tobytes(), marked & 0xFE
