# Difference expansion

`rdh.DifferenceExpansion` · [API](../api.md#rdh.DifferenceExpansion)

## The idea

Take two neighbouring pixels and describe them by their average and their difference.
Doubling the difference frees its lowest bit, which stores one bit of data. The average does
not change, so the pair can be restored exactly.

For example, 206 and 201 have the average 203 and the difference 5. Storing a 1 gives the
difference 2 × 5 + 1 = 11, and the pair becomes 209 and 198.

A map says which pairs were expanded. It is compressed and embedded with the payload.

## Try vertical pairs

Transpose both images at the method boundary to pair pixels down each column.
Use the same direction when extracting. The following example uses the grayscale
`cover.png` from the [quick start](../quickstart.md).

```python
import numpy as np
import rdh

cover = rdh.io.read("cover.png")
method = rdh.DifferenceExpansion()
marked = method.embed(cover.T.copy(), b"hello").T.copy()
payload, restored = method.extract(marked.T.copy())
assert payload == b"hello" and np.array_equal(restored.T, cover)
```

## Limits

- One pass holds less than 0.5 bits per pixel. For more, embed again into the marked image
  and extract in reverse order.
- Pixels can change by many grey levels, so the distortion is higher than with the other
  methods.
- The map makes small payloads inefficient. Noisy, small or heavily clipped images may hold
  nothing, and an all-white image never does.

## Differences from the paper

- The paper compresses the map with JBIG2 or run lengths. This class uses a small
  context-based arithmetic coder.
- The map skips pairs that cannot be changed, because `extract` can recognise them.

[See measurements and limits of the published comparisons](benchmarks.md#published-comparisons).

## Reference

J. Tian, "Reversible data embedding using a difference expansion", *IEEE Transactions on
Circuits and Systems for Video Technology*, vol. 13, no. 8, pp. 890–896, 2003.
