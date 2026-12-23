# rdh

A small, well-tested Python library for reversible data hiding in 8-bit grayscale images.

**Status:** early development. Histogram shifting (Ni et al., 2006) and, on the main branch, difference expansion (Tian, 2003), prediction-error expansion (Thodi and Rodriguez, 2007) and pixel-value ordering (Li et al., 2013) are implemented. The interface may still change.

```
pip install rdh
```

```python
import numpy as np
import rdh

cover = rdh.io.read("cover.png")  # 8-bit grayscale array
method = rdh.HistogramShifting()

bits = method.capacity(cover)  # payload room, in bits
marked = method.embed(cover, b"hello")  # payload is bytes
rdh.io.write("marked.png", marked)

payload, restored = method.extract(marked)
assert payload == b"hello"
assert np.array_equal(restored, cover)  # bit-exact recovery
```

Recovery is exact only if the marked image is stored losslessly. Saving it as JPEG, resizing it or cropping it destroys both the payload and the original.

License: [Apache 2.0](https://github.com/ReversibleDataHiding/rdh/blob/main/LICENSE)
