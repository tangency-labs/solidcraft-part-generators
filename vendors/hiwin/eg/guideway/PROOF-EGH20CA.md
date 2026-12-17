# Proof: EGH20CA

Generator `hiwin.eg.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/eg-guideway/, the way a user gets it.

Source: S15 printed p.57, EGH-CA front section; schematic diagnostic.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof EGH20CA    # writes .proof/EGH20CA/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. HIWIN prints the EG25 drawing for EG20; the overlay is not to scale for this size (printed p.57). Declared gaps (shown, not counted as matching): Block 1 N; Block 1 N side 2; Block T; Block mass kg (model steel volume mm3 shown). Listed differences and gaps: 4.

## Outline against the drawing

Ours to source: max 0.290 mm. Catalog lines not modeled: max 5.907 mm (source to ours; 83616 samples). Source to ours: 95 % within 5.379 mm, mean 1.9947 mm. HIWIN prints the EG25 drawing for EG20; the overlay is not to scale for this size (printed p.57).

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| W | 1 | 42 | - | 42 | +0.000 | 0.005 | match | S15 printed p.57 table (1) block columns; H-H1 is the difference of printed datums |
| H-H1 | 1 | 22 | - | 22 | +0.000 | 0.005 | match | S15 printed p.57 table (1) block columns; H-H1 is the difference of printed datums |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 718.332 mm², Iu 26166.4 mm⁴, Iv 125345.6 mm⁴ (exact integrals over 90 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Diagnostic front-section artwork for the ordered mounting variant. Printed W across and H-H1 up set two independent scales; each axis independently places the outline in model YZ with the page raster. Schematic artwork is not a dimensioned profile; outline differences remain expected.
2. Drawing x/y scale ratio: 0.96704; conservative half-stroke uncertainty: 0.1630 mm. The schematic is not to scale when this ratio differs from 1. No back-solving.
3. Section at the steel front face X=-L1/2. End hardware and the smallest corner curves are omitted; this overlay does not establish a catalog match.
4. Mass is a declared GAP; no density or passing mass comparison is claimed.

## The generator's spec check on the inserted part (45 of 45 pass, 4 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | Block 1 H | 28 | 28.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 H1 | 6 | 6.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 W | 42 | 42.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 L1 | 48.1 | 48.1000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting hole count | 4 | 4 | - | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting diameter 1 | 5 | 5.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting diameter 2 | 5 | 5.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting diameter 3 | 5 | 5.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting diameter 4 | 5 | 5.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting center 1 X | -16 | -16.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting center 1 Y | -16 | -16.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting center 2 X | -16 | -16.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting center 2 Y | 16 | 16.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting center 3 X | 16 | 16.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting center 3 Y | -16 | -16.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting center 4 X | 16 | 16.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting center 4 Y | 16 | 16.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 B | 32 | 32.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 B1 side 1 | 5 | 5.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 B1 side 2 | 5 | 5.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| GAP | Block 1 N | 11 | - | - | S15 p.57 table (1) EGH-SA/CA |
| GAP | Block 1 N side 2 | 11 | - | - | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 C | 32 | 32.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 L | 69.1 | 69.1000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 G | 12 | 12.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 grease attachment | 0 | 0.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 H2 | 6 | 6.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 K2 axis count side -1 | 1 | 1 | - | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 K2 side -1 | 4.15 | 4.1500 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 H3 side -1 | 6 | 6.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 K1 axis count side -1 | 1 | 1 | - | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 K1 side -1 | 12.3 | 12.3000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 top port center Y side -1 | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 K2 axis count side 1 | 1 | 1 | - | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 K2 side 1 | 4.15 | 4.1500 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 H3 side 1 | 6 | 6.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 K1 axis count side 1 | 1 | 1 | - | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 K1 side 1 | 12.3 | 12.3000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 top port center Y side 1 | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 L1 centered span side 1 | 48.1 | 48.1000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 L1 centered span side 2 | 48.1 | 48.1000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 L centered span side 1 | 69.1 | 69.1000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 L centered span side 2 | 69.1 | 69.1000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| GAP | Block T | 7.5 | - | - | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting depth l | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting depth l bore 2 | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting depth l bore 3 | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| PASS | Block 1 mounting depth l bore 4 | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) EGH-SA/CA |
| GAP | Block mass kg (model steel volume mm3 shown) | 0.24 | 34001.9892 | - | S15 p.57 table (1) EGH-SA/CA Weight |

## Pictures (ours only)

![proof-egh20ca-section.png](shots/proof-egh20ca-section.png)
![proof-egh20ca-part.png](shots/proof-egh20ca-part.png)

`proof-egh20ca-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
