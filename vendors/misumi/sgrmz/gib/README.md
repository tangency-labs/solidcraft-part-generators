# MISUMI oil free gibs

`misumi.sgrmz.gib` 0.1.0: flat bronze gibs with embedded solid lubricant (SGRMZ). Source: MISUMI FA catalog 2019 US, p.731. Every data row in `data/`
cites it. Not made, endorsed or checked by MISUMI.

## Codes

`SGRMZ<B>-<T>-<A>`, for example `SGRMZ20-15-120`: B 20 wide, T 15 thick, A 120 long.

| B | T | A |
| --- | --- | --- |
| 15 | 10 | 40, 60, 80, 100, 120 |
| 20 | 15 | 60, 80, 100, 120, 150, 200 |
| 25 | 20 | 80, 100, 120, 150, 200 |
| 30 | 25 | 80, 100, 120, 150, 200 |

A 150, A 200 and SGRMZ15-10-120 have three holes, all others two. Any other code is refused with the reason, in the same words from SolidCraft and
the checker. A code that lacks one hyphen is answered with the code it stands for.

## What is modeled

A block as the front view shows it: A along X, B along Y, the counterbored face on top.

- **Printed and checked:** A, B, T, X at both ends, Y from the upper edge, d1, d2, h, the number of holes and the place of the third.
- **Largest printed value:** the four corners, C0.5 or less, are drawn C0.5.
- **Left out:** the plugs of solid lubricant, which are drawn without a size.
- **Not checked:** tolerances, surface roughness and material.
