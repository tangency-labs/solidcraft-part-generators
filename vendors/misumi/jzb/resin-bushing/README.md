# MISUMI oil-free bushings, polyacetal resin

`misumi.jzb.resin-bushing` 0.1.0: straight and shouldered plain bushings in filled polyacetal. Source: MISUMI FA catalog 2019 US, p.463. Every
data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><d>-<L>`, for example `JZF12-15`: with shoulder, for a 12 mm shaft, 15 mm long behind the shoulder.

| d | L for `JZB` (straight) | L for `JZF` (with shoulder) |
| --- | --- | --- |
| 3 | 3, 4, 5 | the same |
| 4 | 3, 4, 5, 6 | the same |
| 5 | 3, 4, 5, 6, 8 | 3, 4, 5, 6 |
| 6 | 4, 5, 6, 8, 10 | 3, 5, 6, 8, 10 |
| 8 | 5, 6, 8, 10, 12, 15 | the same |
| 10 | 6, 8, 10, 12, 15, 20 | the same |
| 12 | 8, 10, 12, 15, 20 | the same |
| 15 | 10, 12, 15, 20, 25 | the same |
| 16 | 10, 12, 15, 20, 25 | the same |
| 18 | 12, 15, 20, 25, 30 | the same |
| 20 | 15, 20, 25, 30 | 12, 15, 20, 25, 30 |
| 22 | 20, 30 | the same |
| 25 | 20, 25, 30 | the same |
| 30 | 20, 25, 30, 40 | the same |
| 35 | 25, 30, 40 | the same |
| 40 | 30, 40, 50 | the same |
| 50 | 30, 40, 50 | the same |

That is 142 codes, all in `codes.txt`. A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and
from the checker. `JZB22-25` is refused because the page contradicts itself: the L column leaves it out, the table of available types marks it.

## What is modeled

The bushing lies along the X axis. `JZB` runs from x = 0 to x = L. `JZF` has the free face of its shoulder at x = 0; the shoulder is T thick and
the sleeve is L long behind it.

- **Drawn at the middle of the printed limits:** the bore d, after press-fit (the page prints no other), and the outside diameter D.
- **Drawn at nominal size:** L, F and T.
- **b** on the edge of the bore at the first end: C0.3, and from d 12 R0.4 to R0.8, drawn flat with the same legs.
- **The far end is smaller**, for pressing in: a long and, per side, 0.3 mm (`JZB`) or c (`JZF`) smaller than D.
- **Not checked:** the bore of the loose bushing, the round form of b and of the far end of `JZF`, material, allowable temperature.

## Other generators

The PTFE bushings of the facing page are in `misumi.tfzb.ptfe-bushing`, the copper alloy, bronze and steel-backed ones in
`misumi.ofb.oil-free-bushing`.
