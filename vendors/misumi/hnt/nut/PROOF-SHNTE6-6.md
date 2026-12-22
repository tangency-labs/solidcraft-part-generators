# Proof: SHNTE6-6

Generator `misumi.hnt.nut` 0.6.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/shnte-nut/, the way a user gets it.

Source: MISUMI 2019 US p.2757.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof SHNTE6-6    # writes .proof/SHNTE6-6/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 1.250 mm from ours to source exceeds tolerance 0.200 mm. Declared gaps (shown, not counted as matching): nut width 15 (fused into the stopper); stopper thickness and side outline (drawn-only). Listed differences and gaps: 4.

## Outline against the drawing

Ours to source: max 1.250 mm. Catalog lines not modeled: max 3.601 mm (source to ours; 2814 samples). Leaving out 1 listed places; including them: 5.527 mm. Source to ours: 95 % within 3.600 mm, mean 0.5524 mm. The drawing's line is 0.20 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| frame_length | 1 | 16.5 | - | 16.5 | +0.000 | 0.005 | match | Printed label; top view of the drawing compared as a diagnostic |
| frame_width | 1 | 16.4 | - | 16.4 | +0.000 | 0.005 | match | Printed label; top view of the drawing compared as a diagnostic |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 60.600 mm², Iu 2127.5 mm⁴, Iv 2709.2 mm⁴ (exact integrals over 8 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. No independent mass or density is printed.
2. Scaled to the printed frame length, the top view's x/y scale ratio is 1.00 (1.00 would be true to scale). The outline row is a declared diagnostic gap.
3. The stopper is drawn from crest_z (drawn-only) up to the printed shoulder; its thickness is not printed. The drawing also shows the thread hole, which is not on the sectioned face (the underside of the stopper): it is left out of the outline summary as a listed place (a 3 mm circle at the nut center), and the figure with it is given too. The two lines across the nut are its neck edges (printed neck width), also not on the sectioned face; they set the remaining maximum, half the nut width less half the neck (3.6 mm for 6, 3.7 mm for 8), not a model error.
4. Section: the underside of the stopper, z = crest_z: a ring from the stopper outline to the nut footprint. Needs review.

## The generator's spec check on the inserted part (12 of 12 pass, 2 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed nut | 1 | 1 | - | S5 2019 US p.2757 |
| PASS | stopper length | 16.5 | 16.5000 | +-0.005 | S5 2019 US p.2757 |
| PASS | stopper width | 16.4 | 16.4000 | +-0.005 | S5 2019 US p.2757 |
| PASS | thickness | 6.3 | 6.3000 | +-0.005 | S5 2019 US p.2757 |
| PASS | length | 14 | 14.0000 | +-0.005 | S5 2019 US p.2757 |
| PASS | neck | 7.8 | 7.8000 | +-0.005 | S5 2019 US p.2757 |
| PASS | shoulder | 5.5 | 5.5000 | +-0.005 | S5 2019 US p.2757 |
| PASS | nominal thread hole M6 | 6 | 6.0000 | +-0.005 | S5 2019 US p.2757 |
| PASS | hole center 0 | 7 | 7.0000 | +-0.005 | S5 2019 US p.2757; centered in drawing |
| PASS | hole center 1 | 0 | -0.0000 | +-0.005 | S5 2019 US p.2757; centered in drawing |
| PASS | back round, left | 0.9997 | 0.9997 | +-0.005 | S5 2019 US p.2757 |
| PASS | back round, right | 0.9997 | 0.9997 | +-0.005 | S5 2019 US p.2757 |
| GAP | nut width 15 (fused into the stopper) | 15 | 1196.4255 | - | S5 2019 US p.2757 |
| GAP | stopper thickness and side outline (drawn-only) | 0 | 1196.4255 | - | S5 2019 US p.2757 |

## Pictures (ours only)

![proof-shnte6-6-section.png](shots/proof-shnte6-6-section.png)
![proof-shnte6-6-part.png](shots/proof-shnte6-6-part.png)
![proof-shnte6-6-side.png](shots/proof-shnte6-6-side.png)

`proof-shnte6-6-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
