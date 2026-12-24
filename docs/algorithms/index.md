# Choosing a method

| Method | Best for | Largest pixel change |
| --- | --- | --- |
| [Pixel-value ordering](pixel-value-ordering.md) | Very low distortion with small payloads | 1 |
| [Prediction-error expansion](prediction-error-expansion.md) | Large payloads, and a good default | 32 |
| [Histogram shifting](histogram-shifting.md) | The simplest baseline | 1 |
| [Difference expansion](difference-expansion.md) | Comparison with the founding high-capacity method | Large |

## One image, all methods

PSNR for random payloads on the 512 × 512 image *Boat* from the
[USC-SIPI database](https://sipi.usc.edu/database/). A dash means that the payload does not
fit.

| Method | Capacity | 0.01 bpp | 0.05 bpp | 0.1 bpp | 0.2 bpp | 0.4 bpp |
| --- | --- | --- | --- | --- | --- | --- |
| Histogram shifting | 0.022 bpp | 52.03 dB | – | – | – | – |
| Difference expansion | 0.482 bpp | 41.07 dB | 40.35 dB | 39.72 dB | 38.36 dB | 34.72 dB |
| Prediction-error expansion | 0.966 bpp | 59.37 dB | 51.89 dB | 49.49 dB | 43.74 dB | 38.18 dB |
| Pixel-value ordering | 0.090 bpp | 65.55 dB | 56.39 dB | – | – | – |

These are results of this library, not of the original papers. Capacity excludes all side
information, so it is lower than figures that count only the pixels that can carry a bit.
Other images give other results.

[See the full benchmarks, published comparisons and reproduction steps](benchmarks.md).

To measure your own image, run this from a copy of the repository:

```
python benchmarks/measure.py image.png
```
