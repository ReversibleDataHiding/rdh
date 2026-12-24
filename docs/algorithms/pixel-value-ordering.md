# Pixel-value ordering

`rdh.PixelValueOrdering` · [API](../api.md#rdh.PixelValueOrdering)

## The idea

Divide the image into small blocks and sort the pixels of each block. The second largest value
predicts the largest, and the second smallest predicts the smallest. These predictions are
very good in smooth areas.

If such a pair differs by exactly 1, its outer pixel stores one bit: it stays for 0 and moves
outwards by 1 for 1. If the pair differs by more, the outer pixel moves outwards to make room.
Smooth blocks are used first.

## Limits

- The [capacity estimate](../audit.md#capacity-and-parameter-search) can be conservative
  because the search does not optimize every noise limit.
- A block holds at most two bits, so the capacity is low.
- Perfectly flat areas hold nothing, because their pixels do not differ. Artificial images may
  have no capacity.
- Blocks that contain 0 or 255 are skipped.
- No pixel changes by more than 1, so the PSNR is at least 48.13 dB and usually much higher.

## Block size

By default, `embed` tries all sizes from 2 × 2 to 5 × 5 and picks the one with the lowest
expected distortion. Set a size to reproduce a specific experiment:

```python
import rdh

method = rdh.PixelValueOrdering(block=(2, 3))
```

## Differences from the paper

- The parameters and the map of skipped blocks are stored in the lowest bits of the first rows,
  whose original bits are embedded ahead of the payload.
- The map is compressed with a small context-based arithmetic coder.

[See measurements and limits of the published comparisons](benchmarks.md#published-comparisons).

## Reference

X. Li, J. Li, B. Li and B. Yang, "High-fidelity reversible data hiding scheme based on
pixel-value-ordering and prediction-error expansion", *Signal Processing*, vol. 93, no. 1,
pp. 198–205, 2013.
