# Proof: CRGH35CAZAP+CS

Generator `hiwin.crg.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/crg-block/, the way a user gets it.

Source: HIWIN 2024 printed p.183.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof CRGH35CAZAP+CS    # writes .proof/CRGH35CAZAP+CS/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. Declared gaps (shown, not counted as matching): block mass kg. Listed differences and gaps: 6.

## Outline against the drawing

Ours to source: max 0.450 mm. Catalog lines not modeled: max 12.250 mm (source to ours; 38994 samples). Source to ours: 95 % within 11.087 mm, mean 6.2975 mm. The drawing's line is 0.48 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| W | 1 | 70 | - | 70 | +0.000 | 0.005 | match | printed table value |
| H | 1 | 55 | - | 55 | +0.000 | 0.005 | match | printed table value |
| H1 | 1 | 6.5 | - | 6.5 | +0.000 | 0.005 | match | printed table value |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 2671.859 mm², Iu 491191.0 mm⁴, Iv 1290066.5 mm⁴ (exact integrals over 34 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. The end view is one schematic shared by every size of its table: it shows the front face, with screws, grease fitting and hidden lines that the body end face does not have.
2. The central top vector is Z=54.500 mm while shoulders reach printed H=55 mm. The two local top flats are modeled as drawn-only steel reliefs.
3. Drawing x/y scale ratio 1.0000 (1 is to scale). Each axis is scaled by its own printed dimension; half-stroke reading uncertainty X ±0.241 mm, Y ±0.241 mm.
4. The rail raceway profile and the channel around it are drawn-only, read from the p.183 end view (data/profile.csv). No value is back-solved and none is tuned.
5. The maximum-L projections and end-seal outlines are appearance approximations; the spec checker measures only their printed axial dimensions. Scrapers and second seals have printed axial thicknesses and approximate lateral outlines.
6. Block and rail masses are declared gaps: the catalog states no density.

## The generator's spec check on the inserted part (38 of 38 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | body count | 8 | 8 | - | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | every expected body is present | yes | yes | - | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | every body is closed | yes | yes | - | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | L | 124 | 124.0000 | +-0.005 | S179, G99TE24-2410 (2024), printed p.179, table 2-10-17 (SS) |
| PASS | front cap meets end seal | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | rear cap meets end seal | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | L1 | 79 | 79.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | W | 70 | 70.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | H | 55 | 55.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | H1 | 6.5 | 6.5000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | block on the rail center plane | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | installation clearance H1 | 6.5 | 6.5000 | +-0.005 | S182, G99TE24-2410 (2024), printed p.182 |
| PASS | block cylindrical surface count | 6 | 6 | - | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | six mounting holes | 6 | 6 | - | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | mounting nominal M | 8 | 8.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | B | 50 | 50.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | C | 50 | 50.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | center row pitch C | 50 | 50.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | outer holes centered in L | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | center row holes centered in L | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | mounting hole 1 axis position | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | mounting hole 2 axis position | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | mounting hole 3 axis position | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | mounting hole 4 axis position | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | mounting hole 5 axis position | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | mounting hole 6 axis position | 0 | 0.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | B1 | 10 | 10.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | T | 12 | 12.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | blind hole floors | 6 | 6 | - | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | thread depth l | 12 | 12.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | K1 | 22.5 | 22.5000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | K2 | 10 | 10.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | H3 | 19.6 | 19.6000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | G | 12 | 12.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | H2 | 16 | 16.0000 | +-0.005 | S183, G99TE24-2410 (2024), printed p.183 |
| PASS | maximum L with screw heads and seal lips | 129.4 | 129.4000 | +-0.005 | S179, G99TE24-2410 (2024), printed p.179 |
| PASS | front end seal t1 | 2.5 | 2.5000 | +-0.005 | S179, G99TE24-2410 (2024), printed p.179 |
| PASS | rear end seal t1 | 2.5 | 2.5000 | +-0.005 | S179, G99TE24-2410 (2024), printed p.179 |
| GAP | block mass kg | 1.57 | - | - | S183, G99TE24-2410 (2024), printed p.183 |

## Pictures (ours only)

![proof-crgh35cazap-cs-section.png](shots/proof-crgh35cazap-cs-section.png)
![proof-crgh35cazap-cs-part.png](shots/proof-crgh35cazap-cs-part.png)

`proof-crgh35cazap-cs-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
