# MISUMI corner blind brackets and angled brackets

`misumi.hblcs.frame-bracket` 0.1.0: brackets for the HFS5 (slot 6) and HFS6 (slot 8) extrusions. Source: MISUMI FA catalog 2019 US,
p.2702, p.2703 and p.2750. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Code | What | Size | Alterations |
| --- | --- | --- | --- |
| `HBLBCA5`, `SHBLBCA5` | corner blind bracket, two-way | plate 20 x 20, M4 | none |
| `HBLBCB5`, `SHBLBCB5` | corner blind bracket, three-way | plate 20 x 20, M4 | none |
| `HBLBCA6`, `SHBLBCA6` | corner blind bracket, two-way | plate 30 x 30, M6 | none |
| `HBLBCB6`, `SHBLBCB6` | corner blind bracket, three-way | plate 30 x 30, M6 | none |
| `HBL45TS5`, `HBL45TD5` | 45 degree angled bracket | arms 80, width 14 or 34 | SET, SST, SEU, SSU, SEP, SSP; C on `HBL45TS5` |
| `HBL135TS5`, `HBL135TD5` | 135 degree angled bracket | arms 70, width 14 or 34 | SET, SST, SEU, SSU, SEP, SSP; C on `HBL135TS5` |

A leading `S` is cast stainless steel. One alteration per code, for example `HBL45TS5-C`: the page writes one after the part number and prints no code
with two. Only `Z5` is printed as not combining with the screws and nuts, so `C` with a screw set may exist at the vendor; it is left out.

Refused, each with its reason: the corner bracket sets `HBLCS5-B`, `HBLCS6-B`, `HBLCD5-S` and `HBLCD6-S` (the inside of the casting and the
crown of the cap are not printed), and `Z5` (no counterbore size is printed). `HBLCR5` is made by `misumi.hblcr.corner-bracket`; the three-way set `HBLCR6`
on p.2750 is not made yet. On the 6 series, the upright lengths are those printed along the horizontal leg, drawn as the same leg.

## How the part lies

- Corner blind bracket: the outer face of the plate on z = 0. A leg runs along +X, its upright stands at the opposite plate edge, x = 0. The
  three-way type has the same pair along Y. The narrow part of every leg faces outward.
- Angled bracket: the foot along +Y with its mounting face on z = 0, the width along X. The arms of the 45 degree bracket are measured
  from the extreme of the round corner, those of the 135 degree bracket from the sharp corner of the two mounting faces, as printed.

## What is modeled

Printed and checked: all printed lengths, sections, holes, threads and angles. Not printed, scaled from the drawing and marked approximate:
on the angled brackets the arm wall, strut or diagonal, screw boss, webs and corner radius. Left out: the shallow recess in the end plate,
set screws, screws and nuts. `C` threads the 4.2 hole M5 all the way: 15 deep from both sides of a 14 mm wide bracket.
