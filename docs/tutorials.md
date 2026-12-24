# Two experiments with reversible data hiding

Use Python 3.10 or newer, install `rdh>=0.1.0`, and save the
[sample PNG](demo/sample.png) as `cover.png`. Each experiment runs independently.

## From histogram shifting to prediction errors

Suppose a grayscale image contains many pixels at 120 and none at 124. Shift
121, 122 and 123 one level higher. A pixel at 120 can now stay at 120 to
carry a zero or move to 121 to carry a one. On extraction, the receiver
reads those two levels, merges them back into 120 and undoes the shift.

The number of pixels at 120 limits this example. A shaded wall might contain
many shades of gray, yet a pixel on the wall is often close to its neighbours.
Prediction-error expansion uses that local similarity.

Consider a predictor of 120 and an actual pixel of 121. The error is 1.
When it falls in the expansion interval, storing bit 1 maps the error to
`2 × 1 + 1 = 3`. The marked pixel becomes 123. The receiver recovers the
bit from the parity of 3 and the error from floor division by two. Even
negative errors work this way. For example, `-3 // 2` gives -2 and
`-3 % 2` gives 1.

Try both methods on the same image. The library reserves space for the
information needed to undo the changes. The capacity you see is the space
left for your own message.

```python
import numpy as np
import rdh

cover = rdh.io.read("cover.png")
message = "Meet at six".encode()
for method in (rdh.HistogramShifting(), rdh.PredictionErrorExpansion()):
    room = method.capacity(cover) // 8
    print(type(method).__name__, room, "bytes available")
    if room < len(message):
        continue
    marked = method.embed(cover, message)
    data, recovered = method.extract(marked)
    assert data == message and np.array_equal(recovered, cover)
    print(np.count_nonzero(marked != cover), "pixels changed")
```

Compare this with the [two-pair experiment](algorithms/benchmarks.md#why-the-histogram-capacities-differ).
A capacity figure is only meaningful when the number of peaks and the overhead
are known.

## Comparing four methods in Python

Set a common payload before picking a method. A comparison at each method's
maximum capacity would ask some methods to carry much more information than
others. Here every method gets the same bytes. Run the code again at 0.1 bpp
and keep the cases that exceed capacity in your notes.

```python
import numpy as np
import rdh

cover = rdh.io.read("cover.png")
size = round(0.01 * cover.size / 8)
payload = np.random.Generator(np.random.PCG64(0)).bytes(size)
print("Actual bpp", rdh.metrics.bits_per_pixel(8 * size, cover))
for cls in (
    rdh.HistogramShifting,
    rdh.DifferenceExpansion,
    rdh.PredictionErrorExpansion,
    rdh.PixelValueOrdering,
):
    method = cls()
    if method.capacity(cover) < 8 * size:
        print(cls.__name__, "exceeds capacity")
        continue
    marked = method.embed(cover, payload)
    data, restored = method.extract(marked)
    assert data == payload and np.array_equal(cover, restored)
    print(cls.__name__, round(rdh.metrics.psnr(cover, marked), 2), "dB")
```

Higher PSNR means less squared error at the same payload. Here we measure
the marked image. Measuring the restored image would give infinite PSNR
for every successful recovery, hiding the differences between methods.

Now try the [24-photo comparison](algorithms/benchmarks.md#kodak-photographs).
Before ranking methods at a higher rate, restrict the comparison to photos
where both fit and report how many were excluded.
