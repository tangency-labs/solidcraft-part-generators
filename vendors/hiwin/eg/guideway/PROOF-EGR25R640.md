# Proof: EGR25R640

Generator `hiwin.eg.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/eg-guideway/, the way a user gets it.

Source: S15 printed p.58, rail end section only.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof EGR25R640    # writes .proof/EGR25R640/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. Declared gaps (shown, not counted as matching): Rail mass kg/m (model volume mm3 shown). Listed differences and gaps: 5.

## Outline against the drawing

Ours to source: max 0.105 mm. Catalog lines not modeled: max 2.470 mm (source to ours; 24120 samples). Source to ours: 95 % within 1.356 mm, mean 0.5250 mm. The drawing's line is 0.39 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 23 | - | 23 | +0.000 | 0.005 | match | S15 printed p.57 table (1) rail columns |
| HR | 1 | 18 | - | 18 | +0.000 | 0.005 | match | S15 printed p.57 table (1) rail columns |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 359.774 mm², Iu 9894.2 mm⁴, Iv 12793.9 mm⁴ (exact integrals over 72 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Diagnostic rail end section only; this does not prove block or assembly dimensions.
2. Printed WR and HR set independent axes; the outline uses the two scales independently. Drawing x/y scale ratio: 1.00558 (1 means one scale).
3. Rail raceways and the channel seal lip use approximate measured profile points; no drawing match claimed.
4. Half-stroke uncertainty at this size: 0.1968 mm. The catalog schematic is not to scale when its x/y ratio differs from 1; no back-solving was performed.
5. Mass GAP: raceway and recirculation voids are not modeled; block plastic caps and seals are excluded.

## The generator's spec check on the inserted part (94 of 94 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | Rail length | 640 | 640.0000 | +-0.005 | S15 p.56 Table 2-2-22 and Eq.2.2 |
| PASS | WR | 23 | 23.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | HR | 18 | 18.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D count | 11 | 11 | - | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 1 diameter | 11 | 11.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 1 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 1 position E+iP | 20 | 20.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail D 2 diameter | 11 | 11.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 2 center Y | 0 | 0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 2 position E+iP | 80 | 80.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail D 3 diameter | 11 | 11.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 3 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 3 position E+iP | 140 | 140.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail D 4 diameter | 11 | 11.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 4 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 4 position E+iP | 200 | 200.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail D 5 diameter | 11 | 11.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 5 center Y | 0 | 0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 5 position E+iP | 260 | 260.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail D 6 diameter | 11 | 11.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 6 center Y | 0 | 0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 6 position E+iP | 320 | 320.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail D 7 diameter | 11 | 11.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 7 center Y | 0 | 0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 7 position E+iP | 380 | 380.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail D 8 diameter | 11 | 11.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 8 center Y | 0 | 0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 8 position E+iP | 440 | 440.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail D 9 diameter | 11 | 11.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 9 center Y | 0 | 0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 9 position E+iP | 500 | 500.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail D 10 diameter | 11 | 11.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 10 center Y | 0 | 0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 10 position E+iP | 560 | 560.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail D 11 diameter | 11 | 11.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 11 center Y | 0 | 0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail D 11 position E+iP | 620 | 620.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail d count | 11 | 11 | - | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 1 diameter | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 1 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 1 position E+iP | 20 | 20.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail d 2 diameter | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 2 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 2 position E+iP | 80 | 80.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail d 3 diameter | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 3 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 3 position E+iP | 140 | 140.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail d 4 diameter | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 4 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 4 position E+iP | 200 | 200.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail d 5 diameter | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 5 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 5 position E+iP | 260 | 260.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail d 6 diameter | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 6 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 6 position E+iP | 320 | 320.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail d 7 diameter | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 7 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 7 position E+iP | 380 | 380.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail d 8 diameter | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 8 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 8 position E+iP | 440 | 440.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail d 9 diameter | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 9 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 9 position E+iP | 500 | 500.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail d 10 diameter | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 10 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 10 position E+iP | 560 | 560.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail d 11 diameter | 7 | 7.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 11 center Y | 0 | -0.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail d 11 position E+iP | 620 | 620.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail P interval 1 | 60 | 60.0000 | +-0.005 | S15 p.56 Table 2-2-22 |
| PASS | Rail P interval 2 | 60 | 60.0000 | +-0.005 | S15 p.56 Table 2-2-22 |
| PASS | Rail P interval 3 | 60 | 60.0000 | +-0.005 | S15 p.56 Table 2-2-22 |
| PASS | Rail P interval 4 | 60 | 60.0000 | +-0.005 | S15 p.56 Table 2-2-22 |
| PASS | Rail P interval 5 | 60 | 60.0000 | +-0.005 | S15 p.56 Table 2-2-22 |
| PASS | Rail P interval 6 | 60 | 60.0000 | +-0.005 | S15 p.56 Table 2-2-22 |
| PASS | Rail P interval 7 | 60 | 60.0000 | +-0.005 | S15 p.56 Table 2-2-22 |
| PASS | Rail P interval 8 | 60 | 60.0000 | +-0.005 | S15 p.56 Table 2-2-22 |
| PASS | Rail P interval 9 | 60 | 60.0000 | +-0.005 | S15 p.56 Table 2-2-22 |
| PASS | Rail P interval 10 | 60 | 60.0000 | +-0.005 | S15 p.56 Table 2-2-22 |
| PASS | Rail E end 1 | 20 | 20.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail E end 2 | 20 | 20.0000 | +-0.005 | S15 p.56 Eq.2.2 |
| PASS | Rail h | 9 | 9.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail h bore 2 | 9 | 9.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail h bore 3 | 9 | 9.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail h bore 4 | 9 | 9.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail h bore 5 | 9 | 9.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail h bore 6 | 9 | 9.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail h bore 7 | 9 | 9.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail h bore 8 | 9 | 9.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail h bore 9 | 9 | 9.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail h bore 10 | 9 | 9.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| PASS | Rail h bore 11 | 9 | 9.0000 | +-0.005 | S15 p.57 table (1) rail dimensions |
| GAP | Rail mass kg/m (model volume mm3 shown) | 2.67 | 217225.0960 | - | S15 p.57 table (1) rail dimensions Weight |

## Pictures (ours only)

![proof-egr25r640-section.png](shots/proof-egr25r640-section.png)
![proof-egr25r640-part.png](shots/proof-egr25r640-part.png)

`proof-egr25r640-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
