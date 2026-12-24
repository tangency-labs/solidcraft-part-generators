# HIWIN AG angle linear guideway

AG matched sets from HIWIN catalog G99TE24-2410, chapter 2-12: X rails below, Y rails above at a right angle, and at every
crossing one cross-shaped block that rides on both.

```
AG25H2R1000/R1000Z0PII
AG 25 H   2 R 1000 / R 1000 Z0 P II
   |  |   | |  |     |  |    |  | +-- rails per axis: II, or nothing for a single rail
   |  |   | |  |     |  |    |  +---- accuracy P
   |  |   | |  |     |  |    +------- preload Z0, ZA or ZB
   |  |   | |  |     +--+------------ Y rail: mounting and length
   |  |   | +--+--------------------- X rail: mounting and length
   |  |   +-------------------------- blocks per rail (1 or 2)
   |  +------------------------------ load type C or H (no AG20C)
   +--------------------------------- size 20, 25, 30
```

## What is modeled

- **Rails**: the drawn side profile, printed WR and HR, counterbored holes (d, D, h) at the printed pitch and 20 mm end distance.
- **Blocks**: the square body (L1, between H1 and H - H1), the two rail channels, four end caps per block pair of carriages (L, L2),
  the center tab on each cap (C3), mounting holes on all four faces (M, l, B, C, C1, C4), the K1 and K2 screws, the end ports (H2)
  and the grease nipples (G).
- **Grid**: n blocks per rail and n rails per axis give n x n blocks named `Block 1` to `Block 4`, on `X rail 1..2` and `Y rail 1..2`.

## Single rails

Page 203 does not say how a single rail per axis is written. The EG, MG, WE, QH and QW chapters (pp.45, 62, 78, 94, 120) say it has
no symbol, so the code ends in `P`: `AG25C1R340/R340ZAP`. Versions up to 0.1.7 asked for a numeral `I`; that form is now refused, and
the message names the code to use. Parts already in a design rebuild unchanged.

## What is refused

Bottom-mounted (T) rails (their dimensions are in the HG chapter), special (E) blocks and rails, dust protection and lubrication
options, more than two blocks per rail, rails per axis different from blocks per rail, lengths off `L = (n-1)P + 40`, lengths
above 1200 mm, and rails too short for the blocks. Standalone block or rail codes are not published: AG sets are matched.

## Designs

One design per model (`parametric/ag-20h`, `ag-25c`, `ag-25h`, `ag-30c`, `ag-30h`), each with two configuration rows: `N1` and `N2`.

## Conflicts

H2 locates the end port from its own rail base. H3 locates the other carriage's round side screw (the K2 feature) from that same base. The carriages are the same part turned over: X screws use the upper Y rail base, and Y screws use the lower X rail base, at both end caps.
AG20H follows printed H3 = 34 mm as a normal check; the drawing shows about 33.0 mm, but the printed value wins.
AG25C and AG25H use H - H3 = 39 mm: printed 31, drawn 39 from the same base; it fits when measured from the other rail base.
AG30C and AG30H use H - H3 = 50.8 mm as an inference from AG25, not a measurement of an AG30 drawing. Printed 31.2 conflicts with inferred 50.8 from the same base; it fits when measured from the other rail base. These four printed values remain CONFLICT rows in `data/conflicts.csv`.

Table 2-12-15 (p.209) prints 19 holes for the 1180 mm AG20 and AG25 rails and 14 for the 1160 mm AG30 rail. Its own equation, L = (n-1)P + 2E, gives 20 and 15, and the model follows the equation.

Seals, balls and retainers are not modeled. See `not_guaranteed` in `generator.toml`.

The second end-face lube port of each carriage is not cut as a bore.
Drawn on p.210 without a size and not modeled: the two cross-recessed screws in the end face of each cap, the plug opposite each grease nipple and the small chamfers at the mouths of the rail holes.

## Omitted side details

The two half-round notches on the right block side wall in each p.210 2x2-hole view are omitted; each measures about 0.55 mm deep and 1.45 mm high, with 5.0 mm center spacing. They are not shown in the 2x5-hole views. Measured from the drawing; not printed dimensions. No separate AG30 drawing establishes their size.

These small asymmetric features may help distinguish the two sides, but the dimension page
does not identify them as reference-side marks. For mounting, p.16 section 1-11-5
identifies the block datum as the smooth ground surface D and the rail datum as
the side indicated by the arrow on the rail top. Do not select a datum from these omissions alone.
