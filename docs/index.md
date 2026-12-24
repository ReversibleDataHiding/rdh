# Reversible data hiding in Python

`rdh` hides data inside a grayscale image and later gives back both the data and the
**exact** original image, bit for bit. It provides tested implementations of classic
methods, meant as baselines for research.

[Try the browser demo](demo/index.md){ .md-button .md-button--primary }
[Quick start](quickstart.md){ .md-button }

## Try histogram shifting

The published release (0.0.1) includes histogram shifting. For all four methods
and the metrics in these docs, follow the [source installation steps](quickstart.md#install).

```sh
python -m pip install rdh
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
