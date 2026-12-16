# Proof: EGW15CBZAP

Generator `hiwin.eg.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/eg-guideway/, the way a user gets it.

Source: S15 printed p.59, EGW-CB front section; schematic diagnostic.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof EGW15CBZAP    # writes .proof/EGW15CBZAP/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. HIWIN prints the EG25 drawing for EG15; the overlay is not to scale for this size (printed p.59). Declared gaps (shown, not counted as matching): Block 1 N; Block 1 N side 2; Block T; Block mass kg (model steel volume mm3 shown). Listed differences and gaps: 4.

## Outline against the drawing

Ours to source: max 0.523 mm. Catalog lines not modeled: max 5.646 mm (source to ours; 86028 samples). Source to ours: 95 % within 5.232 mm, mean 2.2206 mm. HIWIN prints the EG25 drawing for EG15; the overlay is not to scale for this size (printed p.59).

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| W | 1 | 52 | - | 52 | +0.000 | 0.005 | match | S15 printed p.59 table (3) block columns; H-H1 is the difference of printed datums |
| H-H1 | 1 | 19.5 | - | 19.5 | +0.000 | 0.005 | match | S15 printed p.59 table (3) block columns; H-H1 is the difference of printed datums |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 738.362 mm², Iu 20932.2 mm⁴, Iv 144396.9 mm⁴ (exact integrals over 94 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Diagnostic front-section artwork for the ordered mounting variant. Printed W across and H-H1 up set two independent scales; each axis independently places the outline in model YZ with the page raster. Schematic artwork is not a dimensioned profile; outline differences remain expected.
2. Drawing x/y scale ratio: 1.05288; conservative half-stroke uncertainty: 0.1456 mm. The schematic is not to scale when this ratio differs from 1. No back-solving.
3. Section at the steel front face X=-L1/2. End hardware and the smallest corner curves are omitted; this overlay does not establish a catalog match.
4. Mass is a declared GAP; no density or passing mass comparison is claimed.

## The generator's spec check on the inserted part (42 of 42 pass, 4 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | Block 1 H | 24 | 24.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 H1 | 4.5 | 4.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 W | 52 | 52.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 L1 | 39.8 | 39.8000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting hole count | 4 | 4 | - | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting diameter 1 | 4.5 | 4.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting diameter 2 | 4.5 | 4.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting diameter 3 | 4.5 | 4.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting diameter 4 | 4.5 | 4.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting center 1 X | -13 | -13.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting center 1 Y | -20.5 | -20.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting center 2 X | -13 | -13.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting center 2 Y | 20.5 | 20.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting center 3 X | 13 | 13.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting center 3 Y | -20.5 | -20.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting center 4 X | 13 | 13.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 mounting center 4 Y | 20.5 | 20.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 B | 41 | 41.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 B1 side 1 | 5.5 | 5.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 B1 side 2 | 5.5 | 5.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| GAP | Block 1 N | 18.5 | - | - | S15 p.59 table (3) EGW-SB/CB |
| GAP | Block 1 N side 2 | 18.5 | - | - | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 C | 26 | 26.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 L | 56.8 | 56.8000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 G | 5.7 | 5.7000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 grease attachment | 0 | 0.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 H2 | 5.5 | 5.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 K2 axis count side -1 | 1 | 1 | - | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 K2 side -1 | 3.5 | 3.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 H3 side -1 | 6 | 6.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 K1 axis count side -1 | 1 | 1 | - | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 K1 side -1 | 10.15 | 10.1500 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 top port center Y side -1 | 0 | -0.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 K2 axis count side 1 | 1 | 1 | - | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 K2 side 1 | 3.5 | 3.5000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 H3 side 1 | 6 | 6.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 K1 axis count side 1 | 1 | 1 | - | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 K1 side 1 | 10.15 | 10.1500 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 top port center Y side 1 | 0 | -0.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 L1 centered span side 1 | 39.8 | 39.8000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 L1 centered span side 2 | 39.8 | 39.8000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 L centered span side 1 | 56.8 | 56.8000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 L centered span side 2 | 56.8 | 56.8000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| PASS | Block 1 T1 | 7 | 7.0000 | +-0.005 | S15 p.59 table (3) EGW-SB/CB |
| GAP | Block T | 5 | - | - | S15 p.59 table (3) EGW-SB/CB |
| GAP | Block mass kg (model steel volume mm3 shown) | 0.21 | 28684.6863 | - | S15 p.59 table (3) EGW-SB/CB Weight |

## Pictures (ours only)

![proof-egw15cbzap-section.png](shots/proof-egw15cbzap-section.png)
![proof-egw15cbzap-part.png](shots/proof-egw15cbzap-part.png)

`proof-egw15cbzap-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
