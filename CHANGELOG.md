# Changelog

## 0.1.0

- Add difference expansion, prediction-error expansion and pixel-value ordering alongside histogram shifting.
- Measure PSNR, bits per pixel and optional SSIM with the `ssim` extra.
- Validate the public API and document recovery, byte capacity and unsupported inputs.
- Add a browser demo, reproducible rate-distortion curves and [published comparisons](https://reversibledatahiding.com/algorithms/benchmarks/).

Use 8-bit grayscale input and store marked images losslessly. This version does
not encrypt or authenticate embedded bytes. The methods are research baselines.
The benchmark notes describe differences from the published algorithms.

## 0.0.1

- Introduce histogram shifting, lossless image I/O and round-trip checks.
