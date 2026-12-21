# Proof: QEH30SAZAC+KK

Generator `hiwin.qe.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/qe-guideway/, the way a user gets it.

Source: HIWIN G99TE24-2410, printed p.116.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof QEH30SAZAC+KK    # writes .proof/QEH30SAZAC+KK/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 0.737 mm from ours to source exceeds tolerance 0.456 mm. Declared gaps (shown, not counted as matching): block_kg. Listed differences and gaps: 6.

## Outline against the drawing

Ours to source: max 0.737 mm. Catalog lines not modeled: max 0.800 mm (source to ours; 20100 samples). Source to ours: 95 % within 0.400 mm, mean 0.1833 mm. The drawing's line is 0.46 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 1513.127 mm², Iu 522805.9 mm⁴, Iv 111745.2 mm⁴ (exact integrals over 84 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Diagnostic end-cap face only; no combined assembly outline or match claim. No model coordinates are moved or scaled.
2. The catalog reuses size-30 artwork for other sizes; the proportions are recorded in endviews.csv.
3. Catalog lines not modeled: center roof lip, rounded upper corners, seal lips and end hardware.
4. Only the connected cap boundary is compared; rail, steel outline, fittings, holes and dimension lines are excluded.
5. GAP: the supplied chapter gives masses but no material density. No density fitted to model volume.
6. Printed p.116 end view: x scale 1.095658333 pt/mm from W, y scale 1.095666667 pt/mm from H; x/y scale ratio 0.999992394. Conservative half-stroke uncertainty 0.228173320 mm. Reused schematic artwork; printed labels win. The view includes the rail and end hardware; a bare block center section is not a like-for-like comparison.

## The generator's spec check on the inserted part (17 of 17 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | H | 42 | 42.0000 | +-0.005 | S116 p.116 |
| PASS | H1 | 10 | 10.0000 | +-0.005 | S116 p.116 |
| PASS | K2 | 6 | 6.0000 | +-0.005 | S116 p.116 |
| PASS | G | 12 | 12.0000 | +-0.005 | S116 p.116 |
| PASS | H2 | 8 | 8.0000 | +-0.005 | S116 p.116 |
| PASS | H3 | 9 | 9.0000 | +-0.005 | S116 p.116 |
| PASS | L1 | 41.5 | 41.5000 | +-0.005 | S116 p.116 |
| PASS | L | 74.5 | 74.5000 | +-0.005 | S114 p.114 |
| PASS | L_max | 80.5 | 80.5000 | +-0.005 | S114 p.114 |
| PASS | K1 | 25.75 | 25.7500 | +-0.005 | S116 p.116 |
| PASS | N | 16 | 16.0000 | +-0.005 | S116 p.116 |
| PASS | W | 60 | 60.0000 | +-0.005 | S116 p.116 |
| PASS | B | 40 | 40.0000 | +-0.005 | S116 p.116 |
| PASS | B1 | 10 | 10.0000 | +-0.005 | S116 p.116 |
| PASS | hole_d | 8 | 8.0000 | +-0.005 | S116 p.116 |
| PASS | hole_depth | 12 | 12.0000 | +-0.005 | S116 p.116 |
| PASS | T | 9 | 9.0000 | +-0.005 | S116 p.116 |
| GAP | block_kg | 0.44 | - | - | S116 p.116 |

## Pictures (ours only)

![proof-qeh30sazac-kk-section.png](shots/proof-qeh30sazac-kk-section.png)
![proof-qeh30sazac-kk-part.png](shots/proof-qeh30sazac-kk-part.png)

`proof-qeh30sazac-kk-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
