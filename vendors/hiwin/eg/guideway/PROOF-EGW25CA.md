# Proof: EGW25CA

Generator `hiwin.eg.guideway` 0.2.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/eg-guideway/, the way a user gets it.

Source: S15 printed p.58, EGW-CA front section; schematic diagnostic.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof EGW25CA    # writes .proof/EGW25CA/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 0.972 mm from ours to source exceeds tolerance 0.391 mm. Declared gaps (shown, not counted as matching): Block 1 N; Block 1 N side 2; Block T; Block mass kg (model steel volume mm3 shown). Listed differences and gaps: 4.

## Outline against the drawing

Ours to source: max 0.972 mm. Catalog lines not modeled: max 7.668 mm (source to ours; 86028 samples). Source to ours: 95 % within 6.725 mm, mean 2.8678 mm. The drawing's line is 0.39 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| W | 1 | 73 | - | 73 | +0.000 | 0.005 | match | S15 printed p.58 table (2) block columns; H-H1 is the difference of printed datums |
| H-H1 | 1 | 26 | - | 26 | +0.000 | 0.005 | match | S15 printed p.58 table (2) block columns; H-H1 is the difference of printed datums |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 1362.520 mm², Iu 67534.3 mm⁴, Iv 539804.1 mm⁴ (exact integrals over 94 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Diagnostic front-section artwork for the ordered mounting variant. Printed W across and H-H1 up set two independent scales; each axis independently places the outline in model YZ with the page raster. Schematic artwork is not a dimensioned profile; outline differences remain expected.
2. Drawing x/y scale ratio: 0.99998; conservative half-stroke uncertainty: 0.1957 mm. The schematic is not to scale when this ratio differs from 1. No back-solving.
3. Section at the steel front face X=-L1/2. End hardware and the smallest corner curves are omitted. On EGW blocks so is the ledge below T on one side face, a declared gap: that corner, up to 1 mm, is the largest outline difference. This overlay does not establish a catalog match.
4. Mass is a declared GAP; no density or passing mass comparison is claimed.

## The generator's spec check on the inserted part (47 of 47 pass, 4 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | Block 1 H | 33 | 33.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 H1 | 7 | 7.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 W | 73 | 73.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 L1 | 59 | 59.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting hole count | 4 | 4 | - | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting diameter 1 | 8 | 8.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting diameter 2 | 8 | 8.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting diameter 3 | 8 | 8.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting diameter 4 | 8 | 8.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 thread depth T1 hole 1 | 10 | 10.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 thread depth T1 hole 2 | 10 | 10.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 thread depth T1 hole 3 | 10 | 10.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 thread depth T1 hole 4 | 10 | 10.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 tapped holes open into a pocket | 4 | 4 | - | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting center 1 X | -17.5 | -17.5000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting center 1 Y | -30 | -30.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting center 2 X | -17.5 | -17.5000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting center 2 Y | 30 | 30.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting center 3 X | 17.5 | 17.5000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting center 3 Y | -30 | -30.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting center 4 X | 17.5 | 17.5000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 mounting center 4 Y | 30 | 30.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 B | 60 | 60.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 B1 side 1 | 6.5 | 6.5000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 B1 side 2 | 6.5 | 6.5000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| GAP | Block 1 N | 25 | - | - | S15 p.58 table (2) EGW-SA/CA |
| GAP | Block 1 N side 2 | 25 | - | - | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 C | 35 | 35.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 L | 82.6 | 82.6000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 G | 12 | 12.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 grease attachment | 0 | 0.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 H2 | 8 | 8.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 K2 axis count side -1 | 1 | 1 | - | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 K2 side -1 | 4.55 | 4.5500 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 H3 side -1 | 8 | 8.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 K1 axis count side -1 | 1 | 1 | - | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 K1 side -1 | 16.15 | 16.1500 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 top port center Y side -1 | 0 | 0.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 K2 axis count side 1 | 1 | 1 | - | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 K2 side 1 | 4.55 | 4.5500 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 H3 side 1 | 8 | 8.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 K1 axis count side 1 | 1 | 1 | - | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 K1 side 1 | 16.15 | 16.1500 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 top port center Y side 1 | 0 | 0.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 L1 centered span side 1 | 59 | 59.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 L1 centered span side 2 | 59 | 59.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 L centered span side 1 | 82.6 | 82.6000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 L centered span side 2 | 82.6 | 82.6000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| PASS | Block 1 T1 | 10 | 10.0000 | +-0.005 | S15 p.58 table (2) EGW-SA/CA |
| GAP | Block T | 7.5 | - | - | S15 p.58 table (2) EGW-SA/CA |
| GAP | Block mass kg (model steel volume mm3 shown) | 0.59 | 76881.1122 | - | S15 p.58 table (2) EGW-SA/CA Weight |

## Pictures (ours only)

![proof-egw25ca-section.png](shots/proof-egw25ca-section.png)
![proof-egw25ca-part.png](shots/proof-egw25ca-part.png)

`proof-egw25ca-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
