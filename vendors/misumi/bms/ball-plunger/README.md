# MISUMI ball plungers

`misumi.bms.ball-plunger` 0.1.0: threaded bodies with a spring loaded ball in one end. Source: MISUMI FA catalog 2019 US, p.1748
(stainless, roller, load adjustable) and p.1749 (plastic resin, fine thread, short). Every data row in `data/` cites it. Not made,
endorsed or checked by MISUMI.

## Codes

`<type><M>`, for example `BSX8`.

| Types | What it is | M |
| --- | --- | --- |
| `BSM`, `BSZF` | stainless steel, metal ball, light and heavy load | 2, 3, 4, 5, 6, 8, 10, 12, 16 |
| `BMS`, `BSX` | stainless steel, metal ball, ultra light and extra heavy load | 3, 4, 5, 6, 8, 10, 12, 16 |
| `NBSS`, `NBSM`, `NBSZ`, `NBSX` | stainless steel, plastic ball, ultra light to extra heavy load | 4, 5, 6, 8, 10, 12, 16 |
| `BPRM`, `BPRJ` | roller type with sub balls, metal and plastic ball | 5, 6, 8, 10, 12, 16 |
| `BPCF`, `NPCF` | load adjustable with two nuts, metal and plastic ball | 8, 10, 12 |
| `BSMN`, `BSZN`, `BNMN`, `BNZN` | plastic resin body with a slot, metal (BS) and plastic (BN) ball, light (M) and heavy (Z) load | 6, 8, 10 |
| `BMPJ`, `BMSJ` | fine thread, light and heavy load | 3, 4, 5, 6, 8 |
| `BPK` | short | 3, 4, 5, 6, 8 |

That is 107 codes, all of them in `codes.txt`. Any other size is refused with the printed list and the near code. `NBSS3` is refused because
the page prints no plastic ball size at M3.

## What is modeled

The axis is X. The end face of the body on the ball side is x = 0, the ball stands S out of it to -x, and the socket, slot or nuts are at x = L.
The body and the ball are separate bodies, and so are both nuts of the load adjustable types.

- **Printed and checked:** the thread M with its designation, the ball d, S, L, the hex socket B and l, the h hole of the roller types, the slot
  width a, and for the load adjustable types the inner thread M2 and its depth l, the nuts and their hexagons, and C.
- **Scaled from the drawing, not checked:** the slot depth of the plastic resin types and the length of the h hole.
- **Not drawn, no size printed:** spring, spacer, sub balls and the cup that holds them (with the small
  hole in its floor), the bore for ball and spring, end chamfers, the cone below the hex socket, and the screwdriver slits of `BPCF` and `NPCF`.
- **Stated on the part, not checked:** load, material, ball material, spring material, surface treatment.

The nuts of `BPCF` and `NPCF` are drawn at C, the position at shipping. The ball is drawn at the minimum load.

## Other generators

Spring plungers with a pin (`PJLTP`, `PJLH`, `PJLR` and more) are made by `misumi.pjl.spring-plunger`.
