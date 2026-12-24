# HIWIN QH quiet heavy-load linear guideway

`hiwin.qh.guideway` 0.2.1: type a model number and get the rail, the block or
the rail with its blocks. Source: HIWIN Linear Guideway catalog G99TE24-2410
(2024), printed pages 94-106 (PDF page = printed page + 3). Status: needs
review. Not made, endorsed or checked by HIWIN.

## Codes

| Part | Model number (p.94) | Example |
| --- | --- | --- |
| Block | `QHH`/`QHW`, size, `C/H` load, `A/B/C` mounting, `Z0/ZA`, accuracy, `M` | `QHW25CCZAH` |
| Rail with blocks | block, count, `R`, length, `Z0/ZA/ZB`, accuracy `C/H/P/SP/UP`, `M` | `QHH25CA2R640ZAC` |

Dust protection `+ZZ`, `+KK` or `+DD` sets the block length from p.100 table
2-5-17. `codes.txt` has every block row alone and on a rail, and the refused examples.

A rail alone is ordered as `HGR` (p.94: QH and HG share the identical rails), for example `HGR25R640C`; `hiwin.hg.guideway`
makes it. `QHR` is not a catalog code and is refused with the `HGR` code to use.

Refused, with the rule in the message: special `E` parts, bottom mounted `T`
rails (no hole dimensions in this chapter), matched rail sets (`II`, `III`, `IV` and up), `E2`
units, `RC` caps, more than 4 blocks per rail, blocks that do not fit, lengths
that are not 2E + nP, lengths outside 100-4000 mm, `ZB` on size 15, stainless
above size 25 and unlisted block rows.

## Model

Rail along X, width along Y, rail bottom at Z = 0. A block inserted alone keeps
that datum, so H and H1 are the printed assembly heights.

| Printed label | Geometry |
| --- | --- |
| WR, HR | rail section extents |
| D, h, d, P, E | counterbored holes along the rail |
| H, H1, W, L1 | steel block body |
| N | block side minus rail side (assembly only) |
| B, B1, C, Mxl, M, Ø | four nominal mounting holes; blind to l on square blocks |
| T | left side step below the top face, seen from the grease nipple end |
| T1 | flange thickness (flange blocks) |
| T2 | hole length above the underside relief (CB and CC blocks) |
| L, end seal t1 | end caps with their end seals |
| G, H2 | grease nipple projection and axis height |
| K1, K2, H3 | top and side lubrication ports in the end caps |

Drawn-only values are in `data/drawn.csv` and `data/profiles.csv`. The p.103
and p.104 end views are to scale at size 25 (x/y ratio 1.000 on the rail);
other sizes scale the profiles with their printed WR and HR. These values are
appearance, approximate, and carry a half-stroke uncertainty of about 0.18 mm
at size 25. Printed labels win where the drawing differs (the p.103 view draws
the T step near 13.5 mm on a size where the table prints 8).

The side lubrication ports of the end caps are on the right face of the block
seen from the grease nipple end (p.103 side view): the -Y face of the model.

## Shape revisions

A part saved in a design keeps the shape it was inserted with, also after a link update; insert the code again for the
newest shape (`docs/designs.md`, "Shape revisions"). `qh-guideway`:

- 1: as first released; the side ports of the end caps are on the left face seen from the nipple end.
- 2 (0.2.0): the side ports are on the right face, as p.103 draws them (blocks and rails with blocks).
  From 0.2.1 the same revision also steps in below T on the left side only, as pp.103-106 draw it.

## Checks

[Dimension coverage](DIMENSIONS.md) lists every populated block and rail table
value, its source page, the GAP policy and sample codes by dimension page.

`src/check.py` reads `data/` only and measures the built bodies: one row per
printed value of every block row and rail size. All 119 QH codes passed with
SolidCraft 0.57 at an earlier revision. The reader and some measurements have
changed since, and the check records are not committed yet, so the generator
stays unpublished until CI passes this revision, its records are kept and
provenance is regenerated from them. Printed masses (block kg, rail kg/m) are declared
GAPs, because the chapter states no density. N on a block inserted alone is a
GAP too and is checked on the assembly codes.

`src/proof.py` compares model end sections with the catalog end views. No
public proof or preview picture has been produced yet. The 30 overlay definitions
reuse size-25 artwork at each size's printed width and height; they are not
30 independently drawn sections. Rescaled overlays cannot establish the
undimensioned profile of another size.

## Not guaranteed

Raceways and the block channel, end caps, seals, ports, nipple diameter and the
underside relief are approximate. Limits of the side walls (end views, read at size 25, left and right as seen from the grease
nipple end): the step below T leaves the face on a 45-degree slope (0.5 mm on `QHH`, p.103), where the model has a square step, and
the `QHH` view has top chamfers of 2.4 mm (left) and 1.9 mm (right) and bottom chamfers 1.9 mm wide and 1.5 mm high. The `QHW`
views (pp.104-106) draw the slope and both chamfers too. Top face recesses, chamfers, screws,
scrapers, seal lips and the ball train are not modeled. Installation, seal and
O-ring tables (pp.99-102) are recorded in `data/` for reference.

The two end-face lube ports are not cut as bores. The grease nipple fits at either end of the block (p.99); pp.103-106 draw it at one end only. Side lube ports are cut on one side face only, the one the page draws.
The drill point at the bottom of the QHH mounting holes and the small recess opposite the grease nipple (top view p.103, small M_Y sketches pp.103-106), drawn without a size, are not modeled.

## Changes

- **0.2.1, corrected:** new blocks step in below T on the left side only, seen from the grease nipple end
  (pp.103-106). Parts already in a design keep their shape.
- **0.2.0, corrected:** the side lubrication ports of new blocks are on the right face seen from the grease nipple end
  (p.103). Parts already in a design keep their shape; see "Shape revisions".
- **0.1.9, changed:** every matched-rail numeral (`V`, `VI`, `X` ...) is refused as not modeled, like `II` to `IV`; the
  numeral `I` is refused because a single rail has no symbol (p.94 note 1).
- **0.1.8, changed:** `QHR` rails are refused: the catalog prints the QH rail's code as `HGR`. A `QHR` rail a design
  already holds rebuilds unchanged.
- **0.1.7, changed:** new standalone `HGR` rails are inserted with `hiwin.hg.guideway`, which builds the same
  catalog rail (same WR, HR, D, h, d, P, E and mass per size): inserting a code such as `HGR25R1600C` finds HG,
  and QH's template reads only `QH` codes, so one generator owns each code. An HGR rail a design already holds,
  inserted with QH 0.1.6, rebuilds unchanged: the link rebuilds from its stored row and parameters, and QH's model
  at its defaults is byte-identical to 0.1.6's (`tests/test_hiwin_qh_hgr_moved.py`).
