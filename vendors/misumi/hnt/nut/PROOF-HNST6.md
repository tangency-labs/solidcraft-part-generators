# Proof: HNST6

Generator `misumi.hnt.nut` 0.3.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hnst-stopper/, the way a user gets it.

Source: MISUMI 2019 US p.2756.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalogue (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HNST6    # writes .proof/HNST6/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance. Declared gaps (shown, not counted as matching): outer corner rounds, clip tabs and the bowed side (drawn-only, not dimensioned). Listed differences and gaps: 4.

## Outline against the drawing

Over 5427 points of the drawing's outline: max 0.479 mm to ours, 95 % within 0.479 mm, mean 0.1667 mm; ours to the drawing: max 0.393 mm. The drawing's line is 0.27 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| frame_length | 1 | 16.5 | - | 16.5 | +0.000 | 0.005 | match | Printed label; top view of the drawing compared as a diagnostic |
| frame_width | 1 | 16.4 | - | 16.4 | +0.000 | 0.005 | match | Printed label; top view of the drawing compared as a diagnostic |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 53.900 mm², Iu 1854.7 mm⁴, Iv 2457.0 mm⁴ (exact integrals over 8 lines and 4 arcs of the end face).

## Differences and gaps (none hidden)

1. No independent mass or density is printed.
2. Scaled to the printed frame length, the top view's x/y scale ratio is 0.99 (1.00 would be true to scale); that ratio, not the model, is what moves the outline distance. The outline row is a declared diagnostic gap.
3. Outer corner rounds are drawn-only (data/hnst-outline.csv). The drawing also shows two clip tabs on each long inner wall, a notch on each short one and a bowed side view; none is dimensioned, so none is modelled and the outline distance includes them.
4. Section: the top face of the frame, z = thickness. Needs review.

## The generator's spec check on the inserted part (6 of 6 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed stopper | 1 | 1 | - | S1 2019 US p.2756 |
| PASS | frame length | 16.5 | 16.5000 | +-0.005 | S1 2019 US p.2756 |
| PASS | frame width | 16.4 | 16.4000 | +-0.005 | S1 2019 US p.2756 |
| PASS | thickness | 3.9 | 3.9000 | +-0.005 | S1 2019 US p.2756 |
| PASS | opening length | 14.2 | 14.2000 | +-0.005 | S1 2019 US p.2756 |
| PASS | opening width | 15.2 | 15.2000 | +-0.005 | S1 2019 US p.2756 |
| GAP | outer corner rounds, clip tabs and the bowed side (drawn-only, not dimensioned) | 0 | 210.2115 | - | S1 2019 US p.2756 |

## Pictures (ours only)

![proof-hnst6-section.png](shots/proof-hnst6-section.png)
![proof-hnst6-part.png](shots/proof-hnst6-part.png)
![proof-hnst6-side.png](shots/proof-hnst6-side.png)

`proof-hnst6-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
