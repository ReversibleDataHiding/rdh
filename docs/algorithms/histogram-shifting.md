# Histogram shifting

`rdh.HistogramShifting` · [API](../api.md#rdh.HistogramShifting)

## The idea

Count how often each pixel value occurs. The most common value is the *peak*, and a value
that is rare or unused is the *minimum*. All values between them move one step towards the
minimum, which frees the value next to the peak. Each peak pixel then stores one bit: it
stays for 0 and moves into the freed value for 1.

## Limits

- The capacity is at most the number of pixels at the peak, so it is low for images with a
  flat histogram.
- This class uses one pair of peak and minimum. The paper also describes using several.
- No pixel changes by more than 1, so the PSNR is at least 48.13 dB.

## Differences from the paper

- The peak and minimum are stored in the lowest bits of the first 16 pixels, whose original
  bits are embedded ahead of the payload. The paper sends them separately.
- The pair is chosen for the largest usable payload, which is not always the highest peak
  and the lowest minimum.

[See measurements and limits of the published comparisons](benchmarks.md#published-comparisons).

## Reference

Z. Ni, Y.-Q. Shi, N. Ansari and W. Su, "Reversible data hiding", *IEEE Transactions on
Circuits and Systems for Video Technology*, vol. 16, no. 3, pp. 354–362, 2006.
