# Proof: HBLFS6

Generator `misumi.hblfs.bracket` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hblfs-bracket/, the way a user gets it.

Source: MISUMI 2019 US p.2735.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HBLFS6    # writes .proof/HBLFS6/proof.pdf (pip install pypdf pypdfium2 pillow; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. Listed differences and gaps: 3.

## Outline against the drawing

Over 1407 points of the drawing's outline: max 0.011 mm to ours, 95 % within 0.010 mm, mean 0.0022 mm; ours to the drawing: max 0.011 mm. The drawing's line is 0.55 mm wide; every point of it is held to half that from ours.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| Base leg | 1 | 28 | - | 28 | +0.000 | 0.005 | match | Printed leg; section at outer rib, without transverse tabs |
| Upright leg | 1 | 28 | - | 28 | +0.000 | 0.005 | match | Printed leg; section at outer rib, without transverse tabs |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

Section of the inserted part: area 487.600 mm², Iu 24951.0 mm⁴, Iv 24951.0 mm⁴ (exact integrals over 5 lines and 2 arcs of the end face).

## Differences and gaps (none hidden)

1. Drawn-only ribs, tabs and curved boundary. Side scales 0.895179 and 0.895214 pt/mm; half-stroke uncertainty 0.274247 mm. No back-solving.
2. Option C: M5 cover taps at 12 from heel go through each side wall, as drawn; no depth is printed. Pitch and bore are not printed: coarse M5, bore approximate. Set accessories are metadata.
3. Outer-rib comparison selects only the solid casting perimeter, excluding tabs, the optional M5 circle and hidden lines. Backside reliefs: not modeled (drawn with hidden lines, no size printed). The printed mass is not compared: no vendor page gives a density for it.

## The generator's spec check on the inserted part (17 of 17 pass)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed casting | 1 | 1 | - | S1 2019 US p.2735 |
| PASS | width | 20 | 20.0000 | +-0.005 | S1 2019 US p.2735 |
| PASS | base leg | 28 | 28.0000 | +-0.005 | S1 2019 US p.2735 |
| PASS | upright leg | 28 | 28.0000 | +-0.005 | S1 2019 US p.2735 |
| PASS | base tab projection | 0.7 | 0.7000 | +-0.005 | S1 2019 US p.2735 |
| PASS | upright tab projection | 0.7 | 0.7000 | +-0.005 | S1 2019 US p.2735 |
| PASS | upright mounting hole diameter | 6.3 | 6.3000 | +-0.005 | S1 2019 US p.2735 |
| PASS | upright hole from heel | 20 | 20.0000 | +-0.005 | S1 2019 US p.2735 |
| PASS | upright width half left | 10 | 10.0000 | +-0.005 | S1 2019 US p.2735 |
| PASS | upright width half right | 10 | 10.0000 | +-0.005 | S1 2019 US p.2735 |
| PASS | base mounting hole diameter | 6.3 | 6.3000 | +-0.005 | S1 2019 US p.2735 |
| PASS | base hole from heel | 20 | 20.0000 | +-0.005 | S1 2019 US p.2735 |
| PASS | base width half left | 10 | 10.0000 | +-0.005 | S1 2019 US p.2735 |
| PASS | base width half right | 10 | 10.0000 | +-0.005 | S1 2019 US p.2735 |
| PASS | base toe thickness | 4.5 | 4.5000 | +-0.005 | S1 2019 US p.2735 |
| PASS | upright toe thickness | 4.5 | 4.5000 | +-0.005 | S1 2019 US p.2735 |
| PASS | cover taps explicitly omitted | yes | yes | - | S1 2019 US p.2735 |

## Pictures (ours only)

![proof-hblfs6-section.png](shots/proof-hblfs6-section.png)
![proof-hblfs6-part.png](shots/proof-hblfs6-part.png)
![proof-hblfs6-side.png](shots/proof-hblfs6-side.png)

`proof-hblfs6-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
