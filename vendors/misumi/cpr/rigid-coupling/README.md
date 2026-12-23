# MISUMI rigid couplings

`misumi.cpr.rigid-coupling` 0.1.0: rigid shaft couplings with set screws (CPR aluminum, CPRS stainless steel) and clamping ones
(CPRC aluminum, CPRSC stainless steel). Source: MISUMI FA catalog 2019 US, p.1125. Every data row in `data/` cites it.
Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<d1>-<d2>`, for example `CPRC25-8-10`: D 25, bores 8 and 10 mm. d1 is at most d2.

| D | CPR, CPRS bores | CPRC, CPRSC bores |
| --- | --- | --- |
| 16 | 3, 4, 5, 6 | 5, 6 |
| 20 | 5, 6, 8, 10 | 6, 8 |
| 25 | 8, 10, 11, 12 | 8, 10 |
| 32 | 12, 14, 15, 16 | 10, 12, 14 |
| 40 | 15, 16, 18, 20 (CPR only) | 14, 15, 16, 18 (CPRC only) |
| 50 | | 18, 20, 24 (CPRC only) |

A code that is not offered is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

One body along the X axis, the d1 bore at x = 0. +Z is up and -Y is toward the viewer of the catalog's side view.

- **Printed and checked:** D, L, d1, d2, the screw axes at F from each end face, the thread M, and on the clamping types A and the
  width t of the middle cut.
- **Set screw types:** at each end one tapped hole up and one toward the viewer.
- **Clamping types:** a lengthwise slit toward the viewer with a groove opposite it, a cut across the middle in the upper half, and at
  each end a screw hole from above with the tapped hole below the slit.
- **Approximate:** chamfers, the place where the bores meet, the hole above the slit, the slit width, the groove.
- **Left out:** the screws and the counterbores for their heads (no size is printed and no scaling of the drawing gives a sound one).

The slit couplings on p.1124 are another family and are not part of this generator.
