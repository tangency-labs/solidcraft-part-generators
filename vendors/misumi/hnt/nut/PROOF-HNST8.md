# Proof: HNST8

Generator `misumi.hnt.nut` 0.3.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hnst-stopper/, the way a user gets it.

Source: MISUMI 2019 US p.2796.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalogue (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HNST8    # writes .proof/HNST8/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** NOT all matching: outline distance. Declared gaps (shown, not counted as matching): outer corner rounds, clip tabs and the bowed side (drawn-only, not dimensioned). Listed differences and gaps: 4.

## Outline against the drawing

Over 5427 points of the drawing's outline: max 0.609 mm to ours, 95 % within 0.554 mm, mean 0.2036 mm; ours to the drawing: max 0.493 mm. The drawing's line is 0.33 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| frame_length | 1 | 20 | - | 20 | -0.000 | 0.005 | match | Printed label; top view of the drawing compared as a diagnostic |
| frame_width | 1 | 19.4 | - | 19.4 | -0.000 | 0.005 | match | Printed label; top view of the drawing compared as a diagnostic |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 90.928 mm², Iu 4765.8 mm⁴, Iv 5523.1 mm⁴ (exact integrals over 8 lines and 4 arcs of the end face).

## Differences and gaps (none hidden)

1. No independent mass or density is printed.
2. The top view is not drawn to one scale: scaled to the printed frame length, its x/y scale ratio is 0.97 (1.00 would be true to scale). That ratio, not the model, is what moves the outline distance; the outline row is a declared diagnostic gap.
3. Outer corner rounds are drawn-only (data/hnst-outline.csv). The drawing also shows two clip tabs on each long inner wall, a notch on each short one and a bowed side view; none is dimensioned, so none is modelled and the outline distance includes them.
4. Section: the top face of the frame, z = thickness. Needs review.

## The generator's spec check on the inserted part (6 of 6 pass, 1 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed stopper | 1 | 1 | - | S2 2019 US p.2796 |
| PASS | frame length | 20 | 20.0000 | +-0.005 | S2 2019 US p.2796 |
| PASS | frame width | 19.4 | 19.4000 | +-0.005 | S2 2019 US p.2796 |
| PASS | thickness | 3.6 | 3.6000 | +-0.005 | S2 2019 US p.2796 |
| PASS | opening length | 17.2 | 17.2000 | +-0.005 | S2 2019 US p.2796 |
| PASS | opening width | 17.2 | 17.2000 | +-0.005 | S2 2019 US p.2796 |
| GAP | outer corner rounds, clip tabs and the bowed side (drawn-only, not dimensioned) | 0 | 327.3391 | - | S2 2019 US p.2796 |

## Pictures (ours only)

![proof-hnst8-section.png](shots/proof-hnst8-section.png)
![proof-hnst8-part.png](shots/proof-hnst8-part.png)
![proof-hnst8-side.png](shots/proof-hnst8-side.png)

`proof-hnst8-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
