# Correctness review

This review covers the four methods in [0.1.0](https://github.com/ReversibleDataHiding/rdh/releases/tag/v0.1.0)
and the [array layout patch](https://github.com/ReversibleDataHiding/rdh/pull/9).
We checked the inverse operations, array layout, capacity accounting and
boundary cases. The tests exercise finite inputs and do not constitute a
proof for all arrays.

## What to check in each method

| Method | Inverse operation | Limits and tests |
| --- | --- | --- |
| Histogram shifting | Read the peak and adjacent level, reverse the shift, then restore saved low bits. | Account for occupied minima, the 16 header pixels and length fields. No pixel should change by more than one. |
| Difference expansion | Recover the difference from its parity and half-value and combine it with the integer average. | The encoder tests that both bit values fit. Tests cover all 65,536 possible byte pairs, odd widths and full capacity. |
| Prediction-error expansion | Reconstruct the same predictor from restored neighbours. Inside the expanded interval, decode parity and floor-divide the error by two. Outside, undo the shift. | Verify the overflow map, reserved rows, last active carrier, and memory order. |
| Pixel-value ordering | Sort block extrema consistently and undo unit changes using the recorded block and noise parameters. | Skip saturated blocks. Check ties, leftover rows and columns, and images with no unit gaps. |

The methods process pixel arrays, with extra passes for candidate parameter
choices. Histogram shifting searches a fixed 256 × 256 set of bin pairs.
Prediction-error expansion can consider up to 32 thresholds. Pixel-value
ordering considers 16 default block shapes and a search over noise limits.
These searches and cached arrays affect [time and memory](algorithms/benchmarks.md#timing-and-memory).

## Confirmed array layout defect

In 0.1.0, prediction-error expansion can write payload bits into a temporary
copy when a transposed or Fortran-ordered array is used. Six of nine new
tests failed before the correction. The patch writes through NumPy's flat
iterator. The same tests now pass with empty, five-byte and full payloads.
Before upgrading, use `np.ascontiguousarray(cover)` before embedding and verify
the result before discarding the source. A fix cannot reconstruct bits that
were never written to an older file.

## Capacity and parameter search

Capacity describes the payload budget offered by the implementation.
It need not be the highest possible value over every parameter combination.
For example, on a 96 × 96 image with a smooth upper region and a noisy lower
region, the fixed 2 × 2 PVO layout yielded 492 bits at noise limit 255 and
854 bits at limit 1. Skipping more blocks can shrink the compressed map.
The public method uses the conservative budget. The experiment tests an
internal layout and does not imply that 854 bits can be passed to `embed`.

A padded empty location map was also checked. Padding contains zero bits,
and the arithmetic decoder follows its zero branch throughout. Tests cover
changing reserved-row boundaries and both sparse and dense masks.

## Reproduce

From a [development checkout](https://github.com/ReversibleDataHiding/rdh/blob/main/CONTRIBUTING.md),
run `python -m pytest -q`. See the
[method tests](https://github.com/ReversibleDataHiding/rdh/tree/main/tests)
and [historical comparisons](algorithms/benchmarks.md#published-comparisons).
A successful extraction does not authenticate a file or protect the contents
from someone else who knows the method.
