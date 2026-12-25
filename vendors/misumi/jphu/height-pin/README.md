# MISUMI height adjusting pins, counterbored

`misumi.jphu.height-pin` 0.1.0, from the MISUMI FA catalog 2019 US, p.1639 (lower half). Every data row in `data/` cites it. Not made,
endorsed or checked by MISUMI.

## Codes

| Form | Types | Sizes |
| --- | --- | --- |
| `JPHU3-10.00` | JPHU, BJPHU, HJPHU, SJPHU, CJPHU | No. 3, 4, 5, 6, 8; L in 0.01 mm steps; D fixed by the No. |
| `JPHUZ5-10.00-20` | JPHUZ, BJPHUZ, HJPHUZ, SJPHUZ, CJPHUZ | the same No. and L; D in 1 mm steps inside the printed range |

L may be written with fewer decimals: `JPHU3-10` is `JPHU3-10.00`. Any other No., L or D is refused with the printed list or range.

## What is modeled

The pin lies along X as the page draws it: the counterbored face at x = 0, the other face at x = L.

- **Printed and checked:** L, D, d1 (through), d2 and its depth H, which side the counterbore opens to, and the volume that follows from them.
- **Largest printed value:** the outer edges are printed "C0.5 or less"; 0.5 mm is drawn.
- **Not modeled:** tolerances (L +0.01/0, D +-0.1), surface roughness, material, surface treatment and hardness.

`JPHUF` and `JPHUW` are the tapped pins of p.1640: `misumi.jprm.tapped-height-pin`.
