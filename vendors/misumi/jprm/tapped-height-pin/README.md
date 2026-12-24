# MISUMI height adjusting pins, tapped

`misumi.jprm.tapped-height-pin` 0.1.0, from the MISUMI FA catalog 2019 US, p.1640. Every data row in `data/` cites it. Not made, endorsed or
checked by MISUMI.

## Codes

| Form | Types | Sizes |
| --- | --- | --- |
| `JPRM8-20.00` | hex: JPRM, BJPRM, HJPRM | B 8, 10, 13, 17, 19 |
| `JPHUF6-20.00` | round: JPHUF, BJPHUF, HJPHUF | D 6, 8, 10, 12, 16, 20 |
| `BJPHUW10-17.00-W8` | round with wrench flats: JPHUW, BJPHUW, HJPHUW | D 10, 12, 16, 20; W in 1 mm steps inside the printed range |

L goes in 0.01 mm steps inside the range of the size and may be written with fewer decimals: `JPRM8-20` is `JPRM8-20.00`. The thread and its
depth follow from the size: M3 x 5, M5 x 8 or M8 x 12.

## What is modeled

The pin lies along X as the page draws it: the tapped end at x = 0, the other end at x = L. Hex and wrench flats face +Y and -Y.

- **Printed and checked:** L, B, D, W, the thread with its size, depth and end, and that the wrench flats run the whole length.
- **Inside a printed limit:** the outer edges of the round body are printed "C0.5 or less"; 0.5 mm is drawn. When W is D - 1, 0.4 mm is drawn (a
  choice), because 0.5 mm would make the end circle just touch the flats.
- **Chosen:** the tap drill under the thread, and its flat end at the printed thread depth.
- **Not modeled:** the rounded corners at both ends of the hex, drawn without a size.
- **Not checked:** tolerances (L +0.01/0, D and W +-0.1), roughness, material, surface treatment and hardness.

`JPHU` and `JPHUZ` are the counterbored pins of p.1639: `misumi.jphu.height-pin`.
