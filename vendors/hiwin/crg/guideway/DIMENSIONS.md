# CRG dimension coverage

Each value is in `data/*.csv` with its source and page. `src/check.py` measures
the inserted model from body bounds and faces and compares it with these tables.

| Label | Source | How the check reads it |
| --- | --- | --- |
| WR, HR | pp.183-185 | rail body width and height |
| HC | pp.183-185 | top of the cover strip above the rail base |
| D, d, h | pp.183-185 | rail bore diameters; counterbore floor depth |
| P, E | pp.183-185 | bore spacing; both end distances |
| Rail length | p.173 code | rail body length |
| H, H1 | pp.183-185 | block body top and underside above the rail base |
| N (assembly) | pp.183-185 | block side to rail side |
| W, L1 | pp.183-185 | block body width and length |
| L | pp.183-185; p.179 for ZZ, DD, KK | front of front cap to back of rear cap |
| B, C, C1, B1 | pp.183-185 | mounting bore axes and block sides |
| Mxl, M | pp.183-185 | bore diameter; square blocks also the blind depth l |
| T (CRGH, CRGW) | pp.183, 185 | top face to the step on the left side |
| T (CRGL) | p.184 | GAP: the drawing has no edge at T |
| Side walls (drawn) | pp.183-185 | Y of every outer side face: right flush with W/2, left inset below T |
| Bottom chamfers (drawn, CRGH and CRGL) | pp.183-184 | plane of each chamfer face against the drawn line |
| Center thread depth, pocket (drawn, CRGW35) | p.185 | top face to the flat pocket ceiling; pocket diameter; no floor left in the hole |
| T1 (flange) | p.185 | top face to the bolt relief ceiling |
| K1 | pp.183-185 | outer bore axis to the top lube port |
| K2 | pp.183-185 | end of L1 to the side lube port |
| H3 | pp.183-185 | top face to the side lube port |
| G, H2 | pp.183-185 | grease fitting projection; top face to its axis |
| H1 clearance | p.182 | block underside above the rail base |

N needs a rail, so `codes.txt` has at least one assembly for each of the 43
block models.

`tests/test_hiwin_crg.py` requires the printed rail and block dimension rows
for every block model's assembly case, including C1 and T1 for flange blocks
and thread depth l for square blocks. It also requires separate block and rail
mass GAP rows with no measured value and an explanation of the missing density.
Standalone block and rail cases also require their printed rows, with HC only
when the cover strip is present and N reserved for assemblies. For every rail
size, displaced or missing bores and incorrect counterbore depths must fail.
The checker also counts all distinct cylindrical surfaces before selecting D
and d: an extra intermediate-diameter or tilted bore fails even when the
printed diameter groups still match. Each printed mounting position has two
cylindrical surfaces, the through bore and its counterbore (p.183).
These local recipe checks do not replace measurements of the SolidCraft build.

The tables' mounting bolt for the rail, load ratings and static moments are
not dimensions of the part and are not modeled.

## Readings of the drawings

- The end view's T and T1 arrows are read as the side step and, on flange
  blocks, the flange thickness left above the bolt relief.
- The flange center-row bores (C1) of CRGW35CC and CRGW35HC have a thread 7.8 mm deep
  and a pocket of 14 mm diameter below it, measured on p.185. For the other CRGW
  sizes the depth is not known; the bores are blind and taken to depth T (approximate).
- Square blocks are 6-M x l and flange blocks 6-M, as the drawings label them.
- The end cap of a square block stops at the height of the low block of the
  same size (the H2 and H3 differences between the two tables equal the height
  difference).
- Printed labels win over drawn proportions.

## Proof frames

See [DRAWINGS.md](DRAWINGS.md) for vector stroke checks, per-model x/y scales
and half-stroke uncertainties. The proof compares an existing end face of the
first body: the block body for block codes, the steel rail for rail and assembly
codes. Full assembly overlays remain outstanding; spec checks still measure
all required bodies.

## Mass gaps and protection measurements

| Label | Source | Status and measurement |
| --- | --- | --- |
| Block kg, rail kg/m | pp.183-185 | GAP: the catalog states no density; rollers and passages are omitted |
| Maximum L | p.179 table 2-10-17 | measured between appearance projection bodies; lateral placement and diameter approximate |
| t1 | p.179 table 2-10-15 | measured axial span of each separate end seal; outline and placement approximate |
| t2 | p.179 table 2-10-16 | separate front and rear scraper bodies for ZZ and KK |

## Codes by printed page

| Page | Models |
| --- | --- |
| 183 | CRGH15CA, CRGH20CA/HA, CRGH25CA/HA, CRGH30CA/HA, CRGH35CA/HA, CRGH45CA/HA, CRGH55CA/HA, CRGH65CA/HA |
| 184 | CRGL15CA, CRGL20CA/HA, CRGL25CA/HA, CRGL30CA/HA, CRGL35CA/HA, CRGL45CA/HA, CRGL55CA/HA |
| 185 | CRGW15CC, CRGW20CC/HC, CRGW25CC/HC, CRGW30CC/HC, CRGW35CC/HC, CRGW45CC/HC, CRGW55CC/HC, CRGW65CC/HC |

CRGL65 and super heavy size 15 are not tabulated.

CI ordering-code examples cover every block model assembled with each protection
option (SS, ZZ, DD and KK, pp.173 and 179). The local recipe checks exercise
these same codes; actual SolidCraft insertion remains a CI check.

Interchangeable block examples also cover every model with each of Z0H, Z0P,
ZAH and ZAP and all four protection options (p.173). This exercises each
reader option through CI insertion; grades do not change the geometry.
