# MISUMI oil-free bushings, PTFE resin

`misumi.tfzb.ptfe-bushing` 0.1.0: straight and shouldered plain bushings in filled PTFE. Source: MISUMI FA catalog 2019 US, p.464. Every data
row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><d>-<L>`, for example `TFZF12-15`: with shoulder, for a 12 mm shaft, 15 mm long behind the shoulder.

| d | L for `TFZB` (straight) and `TFZF` (with shoulder) |
| --- | --- |
| 3 | 3, 5 |
| 4 | 3, 5, 8 |
| 5 | 5, 8, 10 |
| 6 | 5, 8, 10 |
| 8 | 8, 10, 12, 15 |
| 10 | 8, 10, 12, 15 |
| 12 | 10, 12, 15, 20 |
| 16 | 12, 15, 20, 25 |
| 20 | 15, 20, 25, 30 |

That is 62 codes, all in `codes.txt`. A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and
from the checker; a code without its length is answered with the lengths there are.

## What is modeled

The bushing lies along the X axis. `TFZB` runs from x = 0 to x = L. `TFZF` has the free face of its shoulder at x = 0; the shoulder is T thick and
the sleeve is L long behind it.

- **Drawn at the middle of the printed limits:** the bore d and the outside diameter D, as sold. Pressing the bushing in makes the bore smaller.
- **Drawn at nominal size:** L, F and T.
- **Chamfers a** (C0.3, C0.5 or C0.8) on both ends of the bore, on the far end outside and, for `TFZB`, on the first end outside.
- **Not checked:** the bore after press-fit (a reference value on the page), material, allowable temperature.

## Other generators

The copper alloy, bronze and steel-backed bushings are in `misumi.ofb.oil-free-bushing`.
