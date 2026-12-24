# Quick start

## Install

These examples use the [development version](https://github.com/ReversibleDataHiding/rdh). PyPI release 0.0.1 only includes
histogram shifting. With Python 3.10 or later, run this from the root of the
source checkout that contains these docs (`pyproject.toml` and `docs/`).

```sh
python -m pip install .
```

For SSIM, use `python -m pip install ".[ssim]"` instead.

## Read an image

To run the examples without finding a photo, copy `docs/demo/sample.png` to
`cover.png` in your working directory. This generated grayscale sample has
enough capacity for the message below.

```python
import numpy as np
import rdh

cover = rdh.io.read("cover.png")
```

`cover` is a 2-D NumPy array of type `uint8`. Colour and 16-bit images are rejected, not
converted, because a conversion would already lose information. You can also use any array
of this kind that you made yourself.

## Check the capacity

```python
method = rdh.PredictionErrorExpansion()
bits = method.capacity(cover)
print(bits, "bits, or", bits // 8, "bytes")
```

The capacity depends on the image and the method, and can be 0.

## Embed a payload

```python
marked = method.embed(cover, "Grüße".encode("utf-8"))
rdh.io.write("marked.png", marked)
```

A payload is always `bytes`, so you choose the text encoding. If it does not fit, `embed`
raises [`CapacityError`](api.md#errors):

```python
too_long = bytes(bits // 8 + 1)
try:
    method.embed(cover, too_long)
except rdh.CapacityError as error:
    print(error)
```

## Extract it again

```python
received = rdh.io.read("marked.png")
payload, restored = method.extract(received)

assert payload.decode("utf-8") == "Grüße"
assert np.array_equal(restored, cover)
```

Use the same method that embedded the data. If the image holds no readable payload,
`extract` raises `ExtractionError`. Not every altered image can be recognised, so add your
own checksum to the payload if you need to be sure that it is genuine.

## Measure the distortion

```python
print(rdh.metrics.psnr(cover, marked), "dB")
print(rdh.metrics.bits_per_pixel(8 * len(payload), cover), "bits per pixel")
```

## Test your own method

Write a subclass of [`ReversibleMethod`](api.md#interface) and pass it to the checker. It
tries an empty payload, one byte, half and full capacity, and one byte too many:

```python
from rdh.testing import check_method

check_method(method, cover)
```
