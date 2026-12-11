# Proof: SHNTE8-8

Generator `misumi.hnt.nut` 0.3.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/shnte-nut/, the way a user gets it.

Source: MISUMI 2019 US p.2797.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalogue (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof SHNTE8-8    # writes .proof/SHNTE8-8/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance. Declared gaps (shown, not counted as matching): nut width 17.2 (fused into the stopper); stopper thickness and side outline (drawn-only). Listed differences and gaps: 4.

## Outline against the drawing

Over 5628 points of the drawing's outline: max 3.715 mm to ours, 95 % within 3.415 mm, mean 0.2774 mm, leaving out 1 listed place(s); ours to the drawing: max 0.207 mm. The drawing's line is 0.23 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| frame_length | 1 | 20 | - | 20 | +0.000 | 0.005 | match | Printed label; top view of the drawing compared as a diagnostic |
| frame_width | 1 | 19.4 | - | 19.4 | +0.000 | 0.005 | match | Printed label; top view of the drawing compared as a diagnostic |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 92.160 mm², Iu 4875.5 mm⁴, Iv 5639.9 mm⁴ (exact integrals over 8 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. No independent mass or density is printed.
2. Scaled to the printed frame length, the top view's x/y scale ratio is 1.00 (1.00 would be true to scale). The outline row is a declared diagnostic gap.
3. The stopper is drawn from crest_z (drawn-only) up to the printed shoulder; its thickness is not printed. The drawing also shows the thread hole, which is not on the sectioned face (the underside of the stopper): it is left out of the outline summary as a listed place (a 3 mm circle at the nut centre), and the figure with it is given too. The two lines across the nut are its neck edges (printed neck width), also not on the sectioned face; they set the remaining maximum, half the nut width less half the neck (3.6 mm for 6, 3.7 mm for 8), not a model error.
4. Section: the underside of the stopper, z = crest_z: a ring from the stopper outline to the nut footprint. Needs review.

## The generator's spec check on the inserted part (10 of 10 pass, 2 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed nut | 1 | 1 | - | S6 2019 US p.2797 |
| PASS | stopper length | 20 | 20.0000 | +-0.005 | S6 2019 US p.2797 |
| PASS | stopper width | 19.4 | 19.4000 | +-0.005 | S6 2019 US p.2797 |
| PASS | thickness | 9 | 9.0000 | +-0.005 | S6 2019 US p.2797 |
| PASS | length | 17.2 | 17.2000 | +-0.005 | S6 2019 US p.2797 |
| PASS | neck | 9.8 | 9.8000 | +-0.005 | S6 2019 US p.2797 |
| PASS | shoulder | 6 | 6.0000 | +-0.005 | S6 2019 US p.2797 |
| PASS | nominal thread hole M8 | 8 | 8.0000 | +-0.005 | S6 2019 US p.2797 |
| PASS | hole centre 0 | 8.6 | 8.6000 | +-0.005 | S6 2019 US p.2797; centred in drawing |
| PASS | hole centre 1 | 0 | 0.0000 | +-0.005 | S6 2019 US p.2797; centred in drawing |
| GAP | nut width 17.2 (fused into the stopper) | 17.2 | 1977.9497 | - | S6 2019 US p.2797 |
| GAP | stopper thickness and side outline (drawn-only) | 0 | 1977.9497 | - | S6 2019 US p.2797 |

## Pictures (ours only)

![proof-shnte8-8-section.png](shots/proof-shnte8-8-section.png)
![proof-shnte8-8-part.png](shots/proof-shnte8-8-part.png)
![proof-shnte8-8-side.png](shots/proof-shnte8-8-side.png)

`proof-shnte8-8-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
