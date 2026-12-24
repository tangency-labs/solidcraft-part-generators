# HIWIN RG roller type linear guideway

`hiwin.rg.guideway` 0.2.4 builds catalog envelope models of RGR rails
(mounted from the top, R, or from the bottom, T),
RGH-CA/HA square blocks and RGW-CC/HC flange blocks, alone or on a rail.
Source: HIWIN Linear Guideway G99TE24-2410 (2024), pp.152-171.
Status: independent AI re-read of the rows, including the end caps and the bottom-mounted rail of 0.2.0; not reviewed
by a person. Not made, endorsed or checked by HIWIN.

## Coverage

All 30 printed block rows and SS (default), ZZ, DD and KK lengths are
represented by 120 configuration rows. Rail lengths span 100-4000 mm;
nonstandard end distances follow p.165 (decimal lengths such as 3,982.5 mm
stay). A length that would leave the end holes cut by the rail ends is refused
with the nearest lengths that work (see "Rail ends"). Assemblies support 1, 2, 3 and 4 blocks per rail. The ordered blocks,
the gap between them (the grease fitting length G plus 5 mm, so a fitting never
reaches the next block) and a fitting G beyond each outer block must fit the
rail, or the code is refused. E2, RC, preload, precision and matched-rail
numerals carry metadata; only dust options change the block envelope. A single
rail has no numeral (RGH25CA1R640ZAP, not RGH25CA1R640ZAPI); II and above use I, V
and X only.

`codes.txt` selects configuration rows, every rail size, length endpoints and
option examples. Python tests exercise the full suffix grammar and computed
lengths without building geometry.

Bottom-mounted rails (RGR25T640, RGW35CC2T1000ZAP) have the thread S of depth h
from the rail base (p.171), with the section, pitch and end distance of the
top-mounted rail.

## Rail ends

p.165 gives L = (n-1) P + 2E with E at most P/2 and prints no smallest E; a
different E is agreed with HIWIN (note 3). A length is refused when E is not
more than half the counterbore D (R rails) or half the thread S (T rails),
because the end holes would then run into the end faces. That is geometry, not
a catalog limit. It happens when the length is at most one hole diameter beyond
a multiple of P; the printed standard lengths all stay. One hole less would put
E above P/2, so the holes are never moved to make a length fit.

| Size | P | Refused beyond a multiple of P, R | Refused beyond a multiple of P, T |
|---|---|---|---|
| 15 | 30 | up to 7.5 mm | up to 5 mm |
| 20 | 30 | up to 9.5 mm | up to 6 mm |
| 25 | 30 | up to 11 mm | up to 6 mm |
| 30 | 40 | up to 14 mm | up to 8 mm |
| 35 | 40 | up to 14 mm | up to 8 mm |
| 45 | 52.5 | up to 20 mm | up to 12 mm |
| 55 | 60 | up to 23 mm | up to 14 mm |
| 65 | 75 | up to 26 mm | up to 20 mm |

Versions up to 0.2.3 built these lengths. A part already in a design keeps its
row and its parameters, so it is not refused; only new codes are.

## Checks

The independent checker reads catalog data and measures envelopes, nominal
mounting bores, hole patterns, rail pitch, end distances and counterbores,
plus printed port locations, the width and height of both end caps, and the
thread and depth of every bottom-mounted rail hole, measured from below. Tests cover missing evidence and displaced or
incorrect dimensions. `checks/` holds the spec check of every code in
`codes.txt` for each tested SolidCraft version.

## Gaps

Block mass, rail mass, rail mounting bolts and drawing overlays remain
declared GAPs. No density is assumed. Under each of the two center
threads of RGW a wider bore runs down into the rail channel (p.168 front view).
Its diameter, 1.4 times the thread diameter, and the thread depth are not
printed: the depth is measured on the view drawn as size 35 (5.8 mm) and scaled
to every other size by the printed height that gives the smallest result,
rounded down to 0.1 mm (data/center-holes.csv): 2.3, 1.9, 2.7, 3.3, 5.8, 6.4,
7.7 and 6.9 mm for sizes 15 to 65. RGH p.166 labels all six blind holes 6-M×l; all six have the printed
depth l.

End cap details, grease fitting shapes, port diameters and
depths and the block spacing are appearance, approximate. Seals, roller
block raceways and thread helices are not modeled.

The two end-face lube ports are not cut as bores. The grease nipple fits at either end of the block (p.158); pp.166, 168 and 169 draw it at one end only. Side lube ports are cut on one side face only, the one the page draws.
Drawn on pp.166-170 without a size and not modeled: the shallow recesses along the top face of the block, the two cross-recessed screws and the two small round marks above them on each end face, the slot low in each side of the end caps, and the tap drill with its point below the threads of RGH blocks.

## Shapes read from the drawings

The end views on pp.166 and 168 are drawn to scale as size 35. These shapes
have no printed dimension of their own and are measured there:

- Rail outline (`data/profile.csv`, p.166, to 0.244 mm). WR is the width at
  the rail base; the head is equally wide. Other sizes scale the outline to
  their printed WR and HR, so their chamfers, waist and flanks are approximate.
- RGW underside slope (`data/underside.csv`, p.168): 45 degrees, from the side
  face 0.125 W above H1 down to the underside at H1, to 0.003 W.
- End caps (`data/end-cap.csv`, pp.166 and 168, to 0.3 mm): 69.4 mm wide, with
  the top 47.2 mm above the rail base, in the RGH35 and in the RGW35 views. The
  tables show one cap per size too: L, L1, K2, H - H2 and H - H3 are equal for
  RGH and RGW. Other sizes take 0.9914 of the RGH width and 0.9833 of the RGW
  height, so there the cap is approximate. Side and top ports lie on its faces.
- RGW pockets (p.168): one below each of the four outer holes. The printed T1 is
  the roof. The pocket is 1.4 times the nominal thread diameter wide (to 0.027
  times it), round and coaxial with the hole at its inner end, and open through
  the side face and the underside.

The channel of the block and of its end pieces keeps 0.3 mm to the rail
everywhere. The end seal hides the channel in the drawing, so this clearance is
a modeling choice. The checker measures the base width, the clearance, the
slope and every pocket.

Seen from the grease nipple end, only the left side wall of a block steps in
below the printed T (+Y of the model); the right one (-Y) is flush with W/2, as
drawn on pp.166 and 168. The step is 0.007 W deep (drawn about 0.5 mm at size
35; appearance, approximate).

## Out of scope

RGL, RGS and RGF body types are refused. Stainless
codes, unsupported precision/preload combinations, unknown accessories and
more than 4 blocks per rail are refused with catalog-specific rules.
The special block or rail E has no printed dimensions and is refused. E2 and RC
special geometry is not modeled. No additional part types are claimed by the
design templates.

The edge of the step is square; the pages draw a slope of 0.3 to 0.5 mm there.
T is checked at the side step of the left wall, and the right wall is checked at
W/2 from the center plane. W is the full width above the step.

### Saved replies

`tests/fixtures/rg_real_replies.json` holds measurements of parts built from
version 0.1.1, whose rail base was 0.893 WR wide and whose RGW underside had one
flat land at H-T1 along the body. Its end caps had the full W and H of the block. The tests keep them as evidence that the
checker reports those shapes; they do not show the current recipes. Standalone N
uses measured block outer sides and the centered printed WR datum; assemblies
use both measured rail sides. Neither uses the offset channel walls. Center
opening depth is diagnostic: printed H minus printed HR minus the 0.3 mm
clearance.

Reproduce the vector audit without Chromium:

```sh
python3 -m vendors.hiwin.rg.guideway.src.outline_audit "$CATALOG_PDF" RGW25CC RGH25CA RGR25R1000 > .lane/outline-audit.json
```
