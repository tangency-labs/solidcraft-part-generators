# MISUMI support units, square, standard (C-BSW, C-BSW-SET, C-BUN)

The square bearing supports for the two ends of a ball screw: the fixed side with angular contact bearings and a clamping nut, and the support
side with one radial bearing. Source: MISUMI FA catalog 2019 US, pp.804-805. Not made, endorsed or checked by MISUMI.

## Ordering codes

`<type><No.>`, and `-SET` after a C-BSW number for both sides: `C-BSW15`, `C-BSW15-SET`, `C-BUN10`.

| Code | What it is | No. |
| --- | --- | --- |
| `C-BSW` | fixed side: housing, bearing pair, oil seal, cover, nut | 6, 8S, 8, 10S, 10, 12, 15S, 15, 20 |
| `C-BSW...-SET` | the fixed unit and the support unit that p.805 pairs with it | 6, 10S, 10, 12, 15S, 15, 20 |
| `C-BUN` | support side: housing and radial bearing | 6, 8, 10, 12, 15, 20 |

The S sizes differ in the oil seal shaft diameter. All parts are black oxide.

`C-BSW8S-SET` and `C-BSW8-SET` are refused. The SET table pairs them with `C-BUN6`, whose bore axis is 13 mm above the base, while `C-BSW8S` and
`C-BSW8` have 17 mm, so the screw would not run level. `C-BUN8` has 17 mm. Insert the two units one by one, and ask MISUMI what the SET holds.

## What is modeled

The shaft is the X axis. The mounting face is the bottom, at z = -h. x = 0 is the housing face of the fixed unit on the ball screw side, and the
nut is toward +X. A `C-BUN` alone starts at x = 0. In a SET the support unit stands on the screw side, 100 mm clear of the fixed unit; the
page prints no length between them.

- **Printed and checked:** d, L, L2, L3, B, H, h, B1, H1, P, d1, d2 and its depth, M, T, V and the oil seal shaft diameter; L1 of No. 6, 8S and 8.
  T is the width across the flats of the clamping nut. Only No. 6, 8S and 8 of `C-BSW` and No. 6 and 8 of `C-BUN` are counterbored.
- **L1 of No. 10S to 20:** p.804 draws it to the end of the nut, but the table's own L, L2 and L3 put the nut end 5.5 to 10 mm further out. The
  nut follows L2 and L3. L1 is drawn as the reach of the cover beyond the housing, as p.797 draws it for the same numbers.
- **Scaled from the drawing, approximate:** outer diameter and length of the bearing pair, oil seal section, cover outline and bore, nut length
  and corner circle, length of the support bearing (`data/drawn.csv`, `data/scaled.csv`, `data/scaled-support.csv`).
- **Left out:** collars, the second oil seal of No. 10S to 20, cover screws with their holes in cover
  and housing, the two spanner holes of the flush cover, set screw and its hole, retaining ring, balls and shields, edge chamfers.

The full list is `not_guaranteed` in `generator.toml`.

## Other generators

`misumi.bsq.support-unit` makes the other square fixed-side units (BSQ, BSV, BSA, BSWG, BSWD), `misumi.brw.support-unit` the round ones.
