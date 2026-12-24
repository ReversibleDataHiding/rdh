# Capacity and image quality

On *Boat*, prediction-error expansion has the most room for data. Pixel-value ordering
preserves more image detail at small payloads, but its capacity drops to zero on
the flat tiles below. Check capacity on the image you intend to use.

![PSNR against payload for Boat, Hills, Ramp and Tiles. Higher curves mean less distortion.](rates.svg)

[Download all measurements (CSV)](results.csv)

Each point represents a successful extraction with an exact match for both the payload
and every original pixel. Lines connect measurements for the same method. The horizontal
axis uses a logarithmic scale. PSNR compares the **marked** image with the input,
using a peak of 255. The restored image has infinite PSNR.

## Net capacity in bits

| Image | Histogram shifting | Difference expansion | Prediction-error expansion | Pixel-value ordering |
| --- | ---: | ---: | ---: | ---: |
| Boat | 5,744 | 126,457 | 253,190 | 23,686 |
| Hills | 3,536 | 97,864 | 194,332 | 32,987 |
| Ramp | 447 | 32,707 | 65,203 | 16,182 |
| Tiles | 32,720 | 32,711 | 64,998 | 0 |

The header and other side information are already accounted for. Divide by eight and
round down for the largest payload in bytes. A blank PSNR in the CSV marks a case
where no whole byte fits.

## Published comparisons

These comparisons use the grayscale 512 × 512 *Boat* image. The papers give the image
name and size, but we could not verify their exact input bytes or payload sequences.
The differences below are descriptive, not evidence that one implementation is superior.

| Method | Payload | Published PSNR | Here | Difference |
| --- | ---: | ---: | ---: | ---: |
| Histogram shifting | 5,000 bits | [51.99 dB, Table 12](https://www.mdpi.com/2076-3417/12/5/2502) | 51.99 dB | 0.00 dB |
| Pixel-value ordering | 10,000 bits | [58.05 dB, Table 2](https://doi.org/10.1007/s11554-019-00867-w) | 58.12 dB | +0.07 dB |
| Pixel-value ordering | 20,000 bits | [53.29 dB, Table 3](https://doi.org/10.1007/s11554-019-00867-w) | 53.34 dB | +0.05 dB |

The published columns come from later studies comparing earlier algorithms. Each
difference is rounded to two decimals. The following limits matter when interpreting them.

- **Histogram shifting.** [Ni et al., Table I](https://web.njit.edu/~ansari/papers/06TCAS.pdf#page=6)
  report 7,301 bits at 48.2 dB on *Boat*. Our single-pair method reaches 5,744 bits
  at 51.97 dB. The largest bin in our TIFF has only 5,796 pixels, so this input
  cannot carry 7,301 bits using one peak. The header alone cannot explain the gap.
- **Difference expansion.** [Tian, Table II](https://staff.emu.edu.tr/alexanderchefranov/Documents/CMSE492/Spring2021/Tian2003%20Reversible%20data%20embedding.pdf#page=6)
  reports 44.20 dB for 39,566 bits on *Lena*. This suite uses different images.
  The API accepts whole bytes, and this implementation uses one embedding layer.
  A direct reproduction remains open.
- **Prediction-error expansion.** Our default uses a causal three-neighbour predictor
  and a self-contained overflow map. A comparison with a matching configuration from
  [Thodi and Rodriguez](https://doi.org/10.1109/TIP.2006.891046) remains open.
- **Pixel-value ordering.** The comparison study reports optimized block sizes of
  2 × 4 and 2 × 2 respectively. Here the library picks a block size automatically
  and stores its parameters inside the image.

## Reproduce the results

Use the source checkout containing this page. The published PyPI release 0.0.1
predates the full suite. The CSV records the package metadata version, which
also reads 0.0.1 in this development checkout. The algorithm code is from
[commit 2e6207f](https://github.com/ReversibleDataHiding/rdh/commit/2e6207f).

Download the original [USC-SIPI Boat TIFF](https://sipi.usc.edu/database/download.php?vol=misc&img=boat.512)
as `boat.tif`. The script checks its SHA-256 before starting. We do not redistribute it.
The three other inputs are generated locally. Hills is the demo sample drawn by
`scripts/make_sample.py`. Ramp and Tiles are 256 × 256 integer patterns defined in
`benchmarks/measure.py`.

Run from the repository root in a Python 3.12 virtual environment.

```sh
python -m pip install . numpy==2.5.5 pillow==13.0.0 matplotlib==3.11.2
python benchmarks/measure.py boat.tif --suite docs/algorithms/results.csv
python benchmarks/plot.py
```

Each run uses NumPy PCG64 with seed 0. Every method gets the same bytes for a given
payload length. Target rates are rounded to the nearest whole byte. The CSV records
the actual rate and the SHA-256 of the decoded pixels. We also test the largest
whole-byte payload and, on Boat, 5,000, 10,000 and 20,000 bits when they fit.
