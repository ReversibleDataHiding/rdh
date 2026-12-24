# Prediction-error expansion

`rdh.PredictionErrorExpansion` · [API](../api.md#rdh.PredictionErrorExpansion)

## The idea

Predict each pixel from its left, upper and upper-left neighbours, and look at the error of
that prediction. In natural images most errors are close to 0. Errors within a threshold are
doubled, and the freed lowest bit stores one bit of data. Larger errors move outwards to make
room. `embed` uses the lowest threshold that offers enough room.

Every pixel can carry a bit, not only every second one as in
[difference expansion](difference-expansion.md), and the errors are usually smaller than plain
differences. The result is more capacity with less distortion.

## Limits

!!! warning "Prediction-error expansion in rdh 0.1.0"
    Upgrade to 0.1.1 or later. If you must use 0.1.0, use `cover = np.ascontiguousarray(cover)` with NumPy imported
    as `np`. Transposed and Fortran-ordered inputs can silently lose data in 0.1.0.
    Always verify the recovered bytes and pixels before discarding the original.
    If an earlier result fails verification, re-embed from the original image and message.

- The capacity is less than 1 bit per pixel.
- No pixel changes by more than the threshold, which is at most 32.
- Pixels that could overflow are skipped and listed in a map. Images with large pure white
  areas have little or no capacity.

## Differences from the paper

- The threshold and the overflow map are stored in the lowest bits of the first rows, whose
  original bits are embedded ahead of the payload.
- The map is compressed with a small context-based arithmetic coder.

Later methods, such as Sachnev et al. (2009), predict from pixels on all sides and sort them
by local variance, which distorts less. This class does neither.

[See measurements and limits of the published comparisons](benchmarks.md#published-comparisons).

## References

- D. M. Thodi and J. J. Rodriguez, "Expansion embedding techniques for reversible
  watermarking", *IEEE Transactions on Image Processing*, vol. 16, no. 3, pp. 721–730, 2007.
- V. Sachnev, H. J. Kim, J. Nam, S. Suresh and Y. Q. Shi, "Reversible watermarking algorithm
  using sorting and prediction", *IEEE Transactions on Circuits and Systems for Video
  Technology*, vol. 19, no. 7, pp. 989–999, 2009.
