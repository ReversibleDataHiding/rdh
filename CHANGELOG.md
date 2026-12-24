# Changelog

## 0.1.1

- Fix silent data loss in prediction-error expansion on transposed or
  Fortran-ordered arrays. Writes now update the working array directly.
- Check empty, short and full payloads on non-contiguous inputs. The file
  format is unchanged.
- If you used 0.1.0 on a non-contiguous input, verify the recovered bytes and
  pixels against your originals. If they differ, re-embed from those originals.
  The patch cannot reconstruct data that was never written.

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
