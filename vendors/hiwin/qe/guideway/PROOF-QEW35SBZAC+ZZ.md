# Proof: QEW35SBZAC+ZZ

Generator `hiwin.qe.guideway` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/qe-guideway/, the way a user gets it.

Source: HIWIN G99TE24-2410, printed p.118.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof QEW35SBZAC+ZZ    # writes .proof/QEW35SBZAC+ZZ/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. HIWIN prints the QEW30 drawing for QEW35SB; the overlay is not to scale for this size (printed p.118). Declared gaps (shown, not counted as matching): block_kg. Listed differences and gaps: 6.

## Outline against the drawing

Ours to source: max 1.660 mm. Catalog lines not modeled: max 1.964 mm (source to ours; 20100 samples). Source to ours: 95 % within 1.712 mm, mean 0.8482 mm. HIWIN prints the QEW30 drawing for QEW35SB; the overlay is not to scale for this size (printed p.118).

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 1888.871 mm², Iu 842902.2 mm⁴, Iv 187926.2 mm⁴ (exact integrals over 84 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Diagnostic end-cap face only; no combined assembly outline or match claim. No model coordinates are moved or scaled.
2. The catalog reuses size-30 artwork for other sizes; the proportions are recorded in endviews.csv.
3. Catalog lines not modeled: center roof lip, rounded upper corners, seal lips and end hardware.
4. Only the connected cap boundary is compared; rail, steel outline, fittings, holes and dimension lines are excluded.
5. GAP: the supplied chapter gives masses but no material density. No density fitted to model volume.
6. Printed p.118 end view: x scale 0.909404000 pt/mm from W, y scale 0.884154167 pt/mm from H; x/y scale ratio 1.028558179. Conservative half-stroke uncertainty 0.282756118 mm. Reused schematic artwork; printed labels win. The view includes the rail and end hardware; a bare block center section is not a like-for-like comparison.

## The generator's spec check on the inserted part (17 of 17 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | H | 48 | 48.0000 | +-0.005 | S118 p.118 |
| PASS | H1 | 11 | 11.0000 | +-0.005 | S118 p.118 |
| PASS | K2 | 6.25 | 6.2500 | +-0.005 | S118 p.118 |
| PASS | G | 12 | 12.0000 | +-0.005 | S118 p.118 |
| PASS | H2 | 8.5 | 8.5000 | +-0.005 | S118 p.118 |
| PASS | H3 | 8.5 | 8.5000 | +-0.005 | S118 p.118 |
| PASS | L1 | 51 | 51.0000 | +-0.005 | S118 p.118 |
| PASS | L | 79 | 79.0000 | +-0.005 | S114 p.114 |
| PASS | L_max | 85 | 85.0000 | +-0.005 | S114 p.114 |
| PASS | K1 | 30.3 | 30.3000 | +-0.005 | S118 p.118 |
| PASS | N | 33 | 33.0000 | +-0.005 | S118 p.118 |
| PASS | W | 100 | 100.0000 | +-0.005 | S118 p.118 |
| PASS | B | 82 | 82.0000 | +-0.005 | S118 p.118 |
| PASS | B1 | 9 | 9.0000 | +-0.005 | S118 p.118 |
| PASS | hole_d | 9 | 9.0000 | +-0.005 | S118 p.118 |
| PASS | T | 10 | 10.0000 | +-0.005 | S118 p.118 |
| PASS | T1 | 13 | 13.0000 | +-0.005 | S118 p.118 |
| GAP | block_kg | 0.77 | - | - | S118 p.118 |

## Pictures (ours only)

![proof-qew35sbzac-zz-section.png](shots/proof-qew35sbzac-zz-section.png)
![proof-qew35sbzac-zz-part.png](shots/proof-qew35sbzac-zz-part.png)

`proof-qew35sbzac-zz-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
