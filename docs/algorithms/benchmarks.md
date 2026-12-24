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

## Kodak photographs

Of 480 requests across 24 photos, four methods and five rates, **324 fit**.
All 324 recovered the original pixels and message exactly. The remaining 156
exceeded capacity. At 0.1 bpp, prediction-error expansion worked on every photo.
Pixel-value ordering worked on 13. This matters when comparing image quality
because the set of images that fit changes with the method.

<div id="kodak-explorer" hidden>
<label>Photo <select aria-label="Photo"></select></label>
<label>Payload (bpp) <select aria-label="Payload rate"></select></label>
<div style="overflow-x:auto">
<table>
<caption aria-live="polite"></caption>
<thead><tr><th>Method</th><th>Capacity (bits)</th><th>PSNR (dB)</th><th>SSIM</th><th>Changed</th></tr></thead>
<tbody></tbody>
</table>
</div>
</div>
<link rel="stylesheet" href="../../library.css">
<script type="module" src="../kodak.js"></script>

**Number of photos that fit, out of 24**

| Method | 0.01 bpp | 0.05 | 0.10 | 0.20 | 0.40 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Histogram shifting | 24 | 2 | 1 | 0 | 0 |
| Difference expansion | 24 | 24 | 24 | 24 | 22 |
| Prediction-error expansion | 24 | 24 | 24 | 24 | 24 |
| Pixel-value ordering | 24 | 22 | 13 | 0 | 0 |

At 0.01 bpp all four methods fit the same 24 images. The table shows medians.
PSNR and SSIM compare each marked image with its unmarked grayscale input.

| Method | PSNR (dB) | SSIM |
| --- | ---: | ---: |
| Histogram shifting | 51.34 | 0.9997 |
| Difference expansion | 46.65 | 0.9888 |
| Prediction-error expansion | 60.51 | 0.9996 |
| Pixel-value ordering | 67.09 | 0.9998 |

[Download Kodak measurements](kodak.csv) · [Source file checksums](https://github.com/ReversibleDataHiding/rdh/blob/main/benchmarks/kodak.sha256)

For reproduction, obtain the 24 original PNGs from the
[Kodak collection](https://r0k.us/graphics/kodak/) under the source's terms.
Place `kodim01.png` through `kodim24.png` in a local folder called `kodak`.
The runner verifies SHA-256, converts each file to 8-bit grayscale with
Pillow's `convert("L")` at the original dimensions, and records the resulting
pixel hash. No photographs are redistributed. SSIM uses
[the library defaults](../api.md#rdh.metrics.ssim).

## Timing and memory

These are local measurements on the 384 × 512 Hills sample at 1,968 bits,
using Python 3.12 on Linux and an AMD Ryzen 5 9600X. Each method and rate ran
in a fresh process with one warm-up and five measured round trips.
Times are medians of public calls, excluding disk I/O. Peak resident memory
includes the interpreter, dependencies, warm-up and verification. It measures
the whole process, so differences should be interpreted cautiously.

| Method | Embed (ms) | Extract (ms) | Peak (MiB) |
| --- | ---: | ---: | ---: |
| Histogram shifting | 2.42 | 0.25 | 46.6 |
| Difference expansion | 102.82 | 34.05 | 52.7 |
| Prediction-error expansion | 230.75 | 19.08 | 65.2 |
| Pixel-value ordering | 142.64 | 2.94 | 101.3 |

[Download all measured rates](performance.csv). These timings are hardware
dependent. The following commands use the published wheel from the repository
root in a fresh Python 3.12 environment.

```sh
python -m pip install "rdh[ssim]==0.1.0" numpy==2.5.5 pillow==13.0.0 scikit-image==0.26.0
OPENBLAS_NUM_THREADS=1 python benchmarks/kodak.py kodak --jobs 4 --output kodak.csv
OPENBLAS_NUM_THREADS=1 python benchmarks/performance.py > performance.csv
```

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

### Why the histogram capacities differ

[Ni et al., Table I and Section III](https://web.njit.edu/~ansari/papers/06TCAS.pdf#page=6)
report 7,301 net bits at 48.2 dB on *Boat*. Section III states that all experiments
used **two** peak–minimum pairs. This library uses **one**. In the verified TIFF,
gray levels 148 and 147 occur 5,796 and 5,677 times. One peak cannot carry more
than 5,796 bits even before side information. Our method carries 5,744 bits at
51.97 dB. The two peak counts alone do not tell us which intervals or overhead
the authors used, so the two-pair result remains unverified.

### Difference expansion and pairing direction

[Tian, Table II](https://staff.emu.edu.tr/alexanderchefranov/Documents/CMSE492/Spring2021/Tian2003%20Reversible%20data%20embedding.pdf#page=6)
uses a 512 × 512 grayscale *Lena*. We tested the first five points on a public
grayscale TIFF. We rounded each payload to the nearest byte, with ties to even.
The last three columns give PSNR in dB.

| Paper bits | Tested bits | Tian | Horizontal (default) | Vertical |
| ---: | ---: | ---: | ---: | ---: |
| 39,566 | 39,568 | 44.20 | 42.63 | 44.22 |
| 63,676 | 63,680 | 42.86 | 41.00 | 42.88 |
| 84,066 | 84,064 | 41.55 | 39.52 | 41.21 |
| 101,089 | 101,088 | 40.06 | 38.03 | 40.07 |
| 120,619 | 120,616 | 37.66 | 35.22 | 37.66 |

We tested vertical pairs by transposing the input before embedding. This changes
the differences between paired pixels and the location map. Four vertical results
are within 0.02 dB of Table II. The largest gap is 0.34 dB at 84,064 bits.
The paper uses a different map encoder. We cannot isolate its effect without
the original inputs and encoder settings. Later points exceed our single-layer
capacity of 130,465 bits on this file.

### Prediction-error expansion

At 0.4 bpp on the same TIFF, our default gives **41.71 dB** for 104,856 bits.
[Khan et al., Figure 12](https://doi.org/10.1016/j.ins.2014.03.118) report
37.01 dB at 0.4 bpp for the earlier 2004 method. Their reference 92 predates
[Thodi and Rodriguez (2007)](https://doi.org/10.1109/TIP.2006.891046).
The 4.70 dB gap is a cross-method comparison. The 2007 settings have not been
independently reproduced.

### Pixel-value ordering

On *Lena*, the default yields 60.35 and 56.24 dB at 10,000 and 20,000 bits.
[Tables 2 and 3 of the comparison study](https://doi.org/10.1007/s11554-019-00867-w)
give 60.34 and 56.20 dB. The study optimized block sizes. The library selects
a size automatically and stores its parameters in the marked image.

### Repeat the historical comparisons

[Download the comparison CSV](literature.csv). To repeat these checks, use the
original Boat TIFF below and obtain the [grayscale benchmark file](https://github.com/androbaza/standard-test-images/blob/85842b870bb0140b2da504bc4aaa79e501ef9f1e/lena_gray_512.tif)
separately. Both file checksums are enforced. The repository does not include
either image. The command prints the two largest bins for each image to standard
error and verifies the recovered bytes and pixels for every CSV row.

```sh
python benchmarks/literature.py boat.tif lena_gray_512.tif > comparison.csv
```

## Reproduce the results

The four-image CSV was regenerated with the published 0.1.0 wheel. The 81
measured points and one zero-capacity row match the
[archived development results](https://github.com/ReversibleDataHiding/rdh/blob/v0.1.0/docs/algorithms/results.csv).
Run the scripts from a checkout containing this page.

Download the original [USC-SIPI Boat TIFF](https://sipi.usc.edu/database/download.php?vol=misc&img=boat.512)
as `boat.tif`. The script checks its SHA-256 before starting. We do not redistribute it.
The three other inputs are generated locally. Hills is the demo sample drawn by
`scripts/make_sample.py`. Ramp and Tiles are 256 × 256 integer patterns defined in
`benchmarks/measure.py`.

Run from the repository root in a Python 3.12 virtual environment.

```sh
python -m pip install rdh==0.1.0 numpy==2.5.5 pillow==13.0.0 matplotlib==3.11.2
python benchmarks/measure.py boat.tif --suite docs/algorithms/results.csv
python benchmarks/plot.py
```

Each run uses NumPy PCG64 with seed 0. Every method gets the same bytes for a given
payload length. Target rates are rounded to the nearest whole byte. The CSV records
the actual rate and the SHA-256 of the decoded pixels. We also test the largest
whole-byte payload and, on Boat, 5,000, 10,000 and 20,000 bits when they fit.
