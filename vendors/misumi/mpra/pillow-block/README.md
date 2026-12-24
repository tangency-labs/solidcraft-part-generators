# MISUMI oil-free bushing pillow blocks

`misumi.mpra.pillow-block` 0.1.0: housings with a pressed-in oil-free bushing, as steel flanged housings (`MPRA` round, `MPSA` square, `MPCA`
compact), as a steel tall block (`MPBA`), and as compact aluminum blocks in tall (`MHCTS`, `MHCTW`) and wide form (`MHCAS`, `MHCAW`).
Source: MISUMI FA catalog 2019 US, pp.456-457. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`<type><shaft size>`, for example `MPRA10`, `MHCTS16` or `MHCTW-S30`. `-S` is the form with non-contact seals; its drawn shape is the same.

| Type | Housing | Bushings | Shaft size |
| --- | --- | --- | --- |
| `MPRA` | round flange | 1 | 6, 8, 10, 12, 13, 16, 20, 25, 30 |
| `MPSA` | square flange | 1 | 6, 8, 10, 12, 13, 16, 20, 25, 30 |
| `MPCA` | compact flange, 2 holes to size 13, 4 from 16 | 1 | 6, 8, 10, 12, 13, 16, 20, 25, 30 |
| `MPBA` | tall block | 1 | 6, 8, 10, 12, 13, 16, 20, 25, 30 |
| `MHCTS`, `MHCTS-S` | tall block compact, single | 1 | 10, 12, 16, 20, 25, 30 |
| `MHCTW`, `MHCTW-S` | tall block compact, double | 2 | 10, 12, 16, 20, 25, 30 |
| `MHCAS`, `MHCAS-S` | wide block compact, single | 1 | 10, 12, 16, 20, 25, 30 |
| `MHCAW`, `MHCAW-S` | wide block compact, double | 2 | 10, 12, 16, 20, 25, 30 |

Refused: any other shaft size (the refusal names the printed list), a sealed form of the steel types, and a misplaced `S` or a leading zero
(the refusal names the right code). `codes.txt` builds all 84 offered codes.

## What is modeled

The bore lies along X.

- **Flanged housings:** the mounting face of the flange is at x = 0, the boss points to +x, and the counterbores are in the free face at x = -T.
- **Blocks:** the middle of L is at x = 0 and the top face with the tapped holes is at z = +h above the bore axis. The tall blocks have their datum
  side face at y = -W/2 and the counterbores in the face opposite. The wide blocks have the counterbores from below.
- **Printed and checked:** every letter of the four size tables, except S of the four steel types.
- **Two or three bodies for the aluminum blocks:** `Housing`, `Bushing1` and, for double, `Bushing2`. The steel types are one body, `Main`: the page
  prints no outside diameter for their bushing.
- **Appearance:** the outside diameter of the MHCTS and MHCTW bushings. The tall figure draws it a little inside D and prints no size; it is drawn at D
  and is never a pass of the check.
- **Chosen:** the housing relief beyond L1 is at the middle of its printed limits; threads are cosmetic, on an ISO coarse tap drill.
- **Left out, printed without a size:** retaining rings and their grooves, seals, graphite plugs, the wider openings at the bore ends of the steel
  types, the groove at the flange root, and small edge chamfers and rounds.
