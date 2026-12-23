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

## Documentation and browser demo

From the repository root in a Python virtual environment, build and preview the site with

```sh
sh scripts/build_docs.sh
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

Open [the local demo](http://127.0.0.1:8000/demo/). The build packages the
current checkout into `site/demo/rdh.whl`. The browser loads Python, NumPy and
Pillow from jsDelivr and processes images locally.

### Cloudflare Pages

Use the repository root, build command `sh scripts/build_docs.sh` and output
directory `site`. Use the [v3 build image](https://developers.cloudflare.com/pages/configuration/build-image/)
with Python 3.13. Set `SKIP_DEPENDENCY_INSTALL=1` because the script installs
the documentation dependencies.

Keep `main` as the production branch and verify changes on a branch preview.
Before connecting `reversibledatahiding.com`, open `/demo/` on the preview,
hide a message in the sample image, download the PNG and extract the same
message with the same method.
