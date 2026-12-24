# MISUMI fixing plates for linear bushings

`misumi.lmst.fixing-plate` 0.1.0: the small sheet metal plate that is screwed to a housing and holds a linear bushing by its retaining ring
groove. Source: MISUMI FA catalog 2019 US, p.384. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`LMST<dr>`, for example `LMST16`, for the bushing of a 16 mm shaft. dr is 5, 6, 8, 10, 12, 13, 16, 20, 25 or 30; any other is refused with
this list, in the same words from SolidCraft and from the checker.

## What is modeled

The X axis is the axis of the bushing. The plate stands across it from x = 0 to x = t, on the +Z side.

- **Printed and checked:** the arc D1 about the bushing axis at the lower edge; the width W; the far edge at z = H; the side edges B long; two
  through holes d, P apart, at z = h; C1 on the two far corners.
- **Drawn at nominal size:** D1 (printed 0/-0.1) and t (printed +-0.05).
- **Not checked:** D, F and G (they locate the bushing in its housing), the mass (one value for several sizes), material, roughness.
