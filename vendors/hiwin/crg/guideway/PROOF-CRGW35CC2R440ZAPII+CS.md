# Proof: CRGW35CC2R440ZAPII+CS

Generator `hiwin.crg.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/crg-set/, the way a user gets it.

Source: HIWIN 2024 printed p.185.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof CRGW35CC2R440ZAPII+CS    # writes .proof/CRGW35CC2R440ZAPII+CS/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 0.618 mm from ours to source exceeds tolerance 0.499 mm. Declared gaps (shown, not counted as matching): rail mass kg/m; block 1 block mass kg; block 2 block mass kg. Listed differences and gaps: 10.

## Outline against the drawing

Ours to source: max 0.618 mm. Catalog lines not modeled: max 0.595 mm (source to ours; 5427 samples). Source to ours: 95 % within 0.497 mm, mean 0.1176 mm. The drawing's line is 0.50 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 34 | - | 34 | +0.000 | 0.005 | match | printed table value |
| HR | 1 | 30.2 | - | 30.2 | +0.000 | 0.005 | match | printed table value |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 854.497 mm², Iu 71594.2 mm⁴, Iv 62943.5 mm⁴ (exact integrals over 38 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. The end view is one schematic shared by every size of its table: it shows the front face, with screws, grease fitting and hidden lines that the body end face does not have.
2. Below T, the size-35 drawing shows a 0.500 mm left side inset and a flush right wall. The model uses the drawn left inset (0.005 W) and a flush right wall. Printed W and T remain exact.
3. The drawn rail base has local 0.497 mm steps above Z=0; printed HR remains exact. The steel base flats are modeled from the registered drawing.
4. Drawing x/y scale ratio 1.0000 (1 is to scale). Each axis is scaled by its own printed dimension; half-stroke reading uncertainty X ±0.249 mm, Y ±0.249 mm.
5. The channel roof includes the p.185 drawn-only rise of 0.6 mm at size 35, scaled with HR for other sizes. The two drawn top flats are 0.5 mm deep at size 35, scaled with H.
6. The rail raceway profile and the channel around it are drawn-only, read from the p.183 end view (data/profile.csv). No value is back-solved and none is tuned.
7. This overlay compares only the rail end face, the first body read by the proof runner. The supplementary local assembly-end.svg projects the measured rail and first block end faces; assembly-end.json records the distance and axis scales. Caps, seals and cover strip are excluded.
8. The maximum-L projections and end-seal outlines are appearance approximations; the spec checker measures only their printed axial dimensions. Scrapers and second seals have printed axial thicknesses and approximate lateral outlines.
9. Block and rail masses are declared gaps: the catalog states no density.
10. No rail-only end view is printed: the rail outline is taken out of the assembly view.

## The generator's spec check on the inserted part (93 of 93 pass, 3 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | body count | 18 | 18 | - | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | every expected body is present | yes | yes | - | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | every body is closed | yes | yes | - | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | rail length | 440 | 440.0000 | +-0.005 | S173/S174, printed pp.173-174 |
| PASS | WR | 34 | 34.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | HR | 30.2 | 30.2000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | rail base datum | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | HC | 30.4 | 30.4000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183; with cover strip |
| PASS | rail cylindrical surface count | 22 | 22 | - | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | rail D hole count | 11 | 11 | - | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | D | 14 | 14.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | E first (D) | 20 | 20.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | E last (D) | 20 | 20.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | P (D, worst step) | 40 | 40.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | rail holes on the center line (D) | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | rail d hole count | 11 | 11 | - | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | d | 9 | 9.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | E first (d) | 20 | 20.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | E last (d) | 20 | 20.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | P (d, worst step) | 40 | 40.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | rail holes on the center line (d) | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | counterbore floors | 11 | 11 | - | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | h | 12 | 12.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| GAP | rail mass kg/m | 6.06 | - | - | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | block 1 L | 124 | 124.0000 | +-0.005 | S179, G99TE24-2410 (2024), printed p.179, table 2-10-17 (SS) |
| PASS | block 1 front cap meets end seal | 0 | -0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 rear cap meets end seal | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 L1 | 79 | 79.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 W | 100 | 100.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 H | 48 | 48.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 H1 | 6.5 | 6.5000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 block on the rail center plane | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 installation clearance H1 | 6.5 | 6.5000 | +-0.005 | S182, G99TE24-2410 (2024), printed p.182 |
| PASS | block 1 N | 33 | 33.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 block cylindrical surface count | 10 | 10 | - | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 six mounting holes | 6 | 6 | - | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 mounting nominal M | 10 | 10.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 B | 82 | 82.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 C | 62 | 62.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 C1 | 52 | 52.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 outer holes centered in L | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 center row holes centered in L | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 mounting hole 1 axis position | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 mounting hole 2 axis position | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 mounting hole 3 axis position | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 mounting hole 4 axis position | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 mounting hole 5 axis position | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 mounting hole 6 axis position | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 B1 | 9 | 9.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 T | 12 | 12.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 T1 | 13 | 13.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 K1 | 16.5 | 16.5000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 K2 | 10 | 10.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 H3 | 12.6 | 12.6000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 G | 12 | 12.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 H2 | 9 | 9.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 1 maximum L with screw heads and seal lips | 129.4 | 129.4000 | +-0.005 | S179, G99TE24-2410 (2024), printed p.179 |
| PASS | block 1 front end seal t1 | 2.5 | 2.5000 | +-0.005 | S179, G99TE24-2410 (2024), printed p.179 |
| PASS | block 1 rear end seal t1 | 2.5 | 2.5000 | +-0.005 | S179, G99TE24-2410 (2024), printed p.179 |
| GAP | block 1 block mass kg | 1.75 | - | - | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 L | 124 | 124.0000 | +-0.005 | S179, G99TE24-2410 (2024), printed p.179, table 2-10-17 (SS) |
| PASS | block 2 front cap meets end seal | 0 | -0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 rear cap meets end seal | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 L1 | 79 | 79.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 W | 100 | 100.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 H | 48 | 48.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 H1 | 6.5 | 6.5000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 block on the rail center plane | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 installation clearance H1 | 6.5 | 6.5000 | +-0.005 | S182, G99TE24-2410 (2024), printed p.182 |
| PASS | block 2 N | 33 | 33.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 block cylindrical surface count | 10 | 10 | - | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 six mounting holes | 6 | 6 | - | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 mounting nominal M | 10 | 10.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 B | 82 | 82.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 C | 62 | 62.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 C1 | 52 | 52.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 outer holes centered in L | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 center row holes centered in L | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 mounting hole 1 axis position | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 mounting hole 2 axis position | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 mounting hole 3 axis position | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 mounting hole 4 axis position | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 mounting hole 5 axis position | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 mounting hole 6 axis position | 0 | 0.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 B1 | 9 | 9.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 T | 12 | 12.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 T1 | 13 | 13.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 K1 | 16.5 | 16.5000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 K2 | 10 | 10.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 H3 | 12.6 | 12.6000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 G | 12 | 12.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 H2 | 9 | 9.0000 | +-0.005 | S185, G99TE24-2410 (2024), printed p.185 |
| PASS | block 2 maximum L with screw heads and seal lips | 129.4 | 129.4000 | +-0.005 | S179, G99TE24-2410 (2024), printed p.179 |
| PASS | block 2 front end seal t1 | 2.5 | 2.5000 | +-0.005 | S179, G99TE24-2410 (2024), printed p.179 |
| PASS | block 2 rear end seal t1 | 2.5 | 2.5000 | +-0.005 | S179, G99TE24-2410 (2024), printed p.179 |
| GAP | block 2 block mass kg | 1.75 | - | - | S185, G99TE24-2410 (2024), printed p.185 |

## Pictures (ours only)

![proof-crgw35cc2r440zapii-cs-section.png](shots/proof-crgw35cc2r440zapii-cs-section.png)
![proof-crgw35cc2r440zapii-cs-part.png](shots/proof-crgw35cc2r440zapii-cs-part.png)

`proof-crgw35cc2r440zapii-cs-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
