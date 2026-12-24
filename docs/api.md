# API reference

## Interface

Read `rdh.__version__` to record the installed package version. The four methods
use the same calls and accept nonempty 2-D NumPy arrays with dtype `uint8`.
Capacity is in bits. Payloads must be bytes. Use the same method for both
embedding and extraction. A successful extraction does not authenticate a file.

Subclasses implement `_capacity(self, cover) -> int`, `_embed(self, cover, payload)`
and `_extract(self, marked)`. The last two return a marked array and a
`(payload, restored)` pair respectively. Use the public methods below to run
the input checks.

::: rdh.ReversibleMethod
    options:
      filters: ["!^_"]

## Methods

::: rdh.HistogramShifting

::: rdh.DifferenceExpansion

::: rdh.PredictionErrorExpansion

::: rdh.PixelValueOrdering

## Errors

::: rdh.RDHError
    options:
      inherited_members: false

::: rdh.CapacityError
    options:
      inherited_members: false

::: rdh.ExtractionError
    options:
      inherited_members: false

## Image files

::: rdh.io
    options:
      show_root_heading: false
      show_root_toc_entry: false

## Metrics

::: rdh.metrics
    options:
      show_root_heading: false
      show_root_toc_entry: false

## Round-trip checks

Import the helpers explicitly with `from rdh import testing`.

::: rdh.testing
    options:
      show_root_heading: false
      show_root_toc_entry: false
