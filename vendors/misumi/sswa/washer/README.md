# MISUMI washers for coil springs, SSWA

`misumi.sswa.washer` 0.1.0: flat steel washers that seat a coil spring. Source: MISUMI FA catalog 2019 US, p.2547. Every data row in `data/` cites it. Not made,
endorsed or checked by MISUMI.

## Codes

`SSWA<D>-<t>`: `SSWA15-2.0`; `SSWA15-2` is read the same. D: 5, 7, 9, 11.5, 13, 15, 17, 19, 21, 24, 26, 29, 34, 39. t: 1.0, 2.0, 3.0, 4.0 or 5.0 mm. The hole d follows from D. A code that
is not offered is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

One body on the X axis, a flat face at x = 0. D, d and t are printed and checked, and drawn at the middle of their printed limits (D -0.1/-0.3, d +0.1/+0.3,
t 0/-0.1). The page draws no chamfer.
