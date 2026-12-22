# MISUMI support units, square, fixed side (BSQ, BSV, BSA, BSWG, BSWD)

The fixed-side bearing support of a ball screw: a square housing with angular contact bearings, a collar and a clamping nut. Source: MISUMI FA
catalog 2019 US, pp.796-797.

## Ordering codes

`<type><No.>`, for example `BSQM8`, `BSV10S`, `BSA12`, `BSWG10`.

| Type | What it is | Surface | No. |
| --- | --- | --- | --- |
| `BSQ`, `BSQM` | compact; four tapped holes in the mounting face | black oxide, electroless nickel | 8, 10S, 10, 12, 15 |
| `BSV`, `BSVM` | low profile; two counterbored holes | black oxide, electroless nickel | 6, 8S, 10S, 10, 12, 15, 20 |
| `BSA`, `BSAM` | narrow hole pitch; four through holes in the ears | black oxide, electroless nickel | 10S, 10, 12, 15 |
| `BSWG`, `BSWGN` | standard size with a dowel hole and a slot | black oxide, electroless nickel | 8S, 8, 1022, 10S, 10, 1223, 12, 1526, 1528, 15, 20, 25 |
| `BSWD` | standard size with a urethane damper | black oxide | 1022, 10S, 10, 1223, 12, 1526, 1528, 15, 20, 25 |

The S sizes differ in the oil seal shaft diameter. BSV lists 8S and no 8.

## What is modeled

The axis is X. x = 0 is the housing face on the screw side and the nut is toward +X. The mounting face is the bottom, at z = -h. Seen from the
nut end, +Y is on the right.

- **Printed and checked:** d, L, L1, L2, L3, B, H, h, B1, H1, P, C, d1, d2, ell, Y, the dowel holes, M, the tapped M2 holes, T, the oil seal
  shaft diameter and the BSWD damper's a, b, c, r and t.
- **BSQ letters its lengths differently:** its L2 is the others' L3 (screw-side face to bearing), its L1 the others' L2 (bearing to nut end).
- **Appearance, approximate:** the bearing ring's outer diameter and width, the cover, the collar, the nut's outer diameter and length, the seal
  section and the BSA screw heads. See `not_guaranteed` in `generator.toml`.
