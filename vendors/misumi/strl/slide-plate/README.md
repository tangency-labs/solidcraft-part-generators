# MISUMI oil free slide plates

`misumi.strl.slide-plate` 0.1.0: bronze slide plates with embedded solid lubricant (STRL, STRLU, STRLUP, STRLT). Source: MISUMI FA catalog 2019 US,
p.733. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><W>-<L>`, for example `STRLU30-150`: W 30 wide, L 150 long.

| Type | Thickness | Holes | Offered in |
| --- | --- | --- | --- |
| `STRL` | 10 | counterbored | every W and L |
| `STRLU` | 5 | countersunk | every W and L |
| `STRLUP` | 5 | counterbored | W 20 |
| `STRLT` | 3 | countersunk | W 20 and 30 with L 30, 40, 50, 60 |

| W | L |
| --- | --- |
| 20, 30 | 30, 40, 50, 60, 80, 100, 120, 150, 200, 250, 300 |
| 40 | 40, 60, 80, 100, 120, 150, 200, 250, 300 |
| 50 | 50, 60, 80, 100, 120, 150, 200, 250, 300 |
| 60 | 60, 80, 100, 120, 150, 200, 250, 300 |
| 80 | 80, 100, 120, 150, 200, 250, 300 (two rows of holes) |

Any other code is refused with the reason, in the same words from SolidCraft and the checker. A code that lacks its hyphen is answered with the code
it stands for.

## What is modeled

A plate as the plan view shows it: L along X, W along Y, the face with the screw heads on top.

- **Printed and checked:** L, W, the thickness, the number of holes, X, l1, Y, l2, d, d1, t, the rounded edges R1 around the top face and the
  chamfers C1 around the bottom face.
- **Drawn without a number:** a single row of holes is centered in W, a single hole also in L.
- **Left out:** the plugs of solid lubricant, which are drawn without a size, and the included screws.
- **Not checked:** tolerances, surface roughness and material.
