# Reversible data hiding in Python

`rdh` hides data inside a grayscale image and later gives back both the data and the
**exact** original image, bit for bit. This open-source Python library gives researchers four
classic methods with a shared interface for measuring capacity, comparing image
quality and checking exact recovery.

[Try the browser demo](demo/index.md){ .md-button .md-button--primary }
[View benchmarks](algorithms/benchmarks.md){ .md-button }

[Quick start](quickstart.md) · [Research library](research.md) · [Contribute to rdh](contribute.md)

## Try histogram shifting

```sh
python -m pip install "rdh>=0.1.1"
```

```python
import numpy as np
import rdh

cover = rdh.io.read("cover.png")
marked = rdh.HistogramShifting().embed(cover, b"hello")
payload, restored = rdh.HistogramShifting().extract(marked)
assert payload == b"hello" and np.array_equal(restored, cover)
```

!!! warning "Store marked images losslessly"
    Recovery is exact only if the marked image is stored without any change. Saving it
    as JPEG, resizing it or cropping it destroys both the payload and the original.

## What you get

- **Four methods with one interface:** `capacity`, `embed` and `extract`. See
  [Choosing a method](algorithms/index.md).
- **Self-contained images.** Everything `extract` needs is stored in the marked image,
  and `capacity` already excludes that side information.
- **Clear failures.** A payload that does not fit raises an error and is never cut off.
- **A reusable checker.** [`rdh.testing`](api.md#round-trip-checks) runs the same
  round-trip checks on your own method.

The library works on 8-bit grayscale images in PNG, TIFF or BMP files. It hides data but
does not encrypt it: anyone with the library can extract the payload.
