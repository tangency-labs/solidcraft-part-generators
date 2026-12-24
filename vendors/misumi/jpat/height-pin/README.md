# MISUMI height adjusting pins, press fit

`misumi.jpat.height-pin` 0.1.0, from the MISUMI FA catalog 2019 US, p.1639 (upper half). Every data row in `data/` cites it. Not made,
endorsed or checked by MISUMI.

## Codes

| Form | Types | Sizes |
| --- | --- | --- |
| `JPAT8-15.00` | JPAT (d p6), JPAM (d m6), each also with B, H, S or C in front | d 3, 4, 5, 6, 8, 10, 12; L in 0.01 mm steps; D fixed by d |
| `JPATF8-15.00-12` | JPATF (d p6), JPAMF (d m6), each also with B, H, S or C in front | the same d and L; D 5 to 30 in 1 mm steps with d < D < 5d |

L may be written with fewer decimals: `JPAT8-15` is `JPAT8-15.00`. Any other d, L or D is refused with the printed list or range.

## What is modeled

The pin lies along X as the page draws it: the shank end at x = 0, the head toward +X.

- **Printed and checked:** the shank d and its length l, the head D and its height L, which end the head is on, and the volume that follows.
- **Inside a printed limit:** three edges are printed "C0.5 or less"; 0.5 mm is drawn. When D is only 1 mm more than d, 0.25 mm is drawn on
  all three (a choice), because 0.5 mm would leave no flat under the head.
- **Not modeled:** the relief groove under the head and the center hole in the shank end, both drawn without a size.
- **Not checked:** tolerances (d m6 or p6, l +0.3/0, L +0.01/0, D +-0.1), roughness, material, surface treatment and hardness.
