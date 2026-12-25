# Proof: HBLFS8

Generator `misumi.hblfs.bracket` 0.2.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/hblfs-bracket/, the way a user gets it.

Source: MISUMI 2019 US p.2777.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof HBLFS8    # writes .proof/HBLFS8/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** Everything else checked matches within its stated tolerance. Listed differences and gaps: 3.

## Outline against the drawing

Ours to source: max 0.249 mm. Catalog lines not modeled: max 0.249 mm (source to ours; 1608 samples). Source to ours: 95 % within 0.237 mm, mean 0.0537 mm. The drawing's line is 0.70 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| Base leg | 1 | 43 | - | 43 | +0.000 | 0.005 | match | Printed leg; section at outer rib, without transverse tabs |
| Upright leg | 1 | 43 | - | 43 | +0.000 | 0.005 | match | Printed leg; section at outer rib, without transverse tabs |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

Section of the inserted part: area 1089.362 mm², Iu 137971.9 mm⁴, Iv 137971.9 mm⁴ (exact integrals over 4 lines and 3 arcs of the end face).

## Differences and gaps (none hidden)

1. Drawn-only ribs, tabs and curved boundary. Side scales 0.807488 and 0.807442 pt/mm; half-stroke uncertainty 0.351109 mm. No back-solving. Rib 4.4 mm, measured from the isometric view, uncertainty .615 mm; the side view cannot show it.
2. Option C: M5 cover taps at 12 from heel go through each side wall, as drawn; no depth is printed. Pitch and bore are not printed: coarse M5, bore approximate. Set accessories are metadata.
3. Outer-rib comparison selects only the solid casting perimeter, excluding tabs, the optional M5 circle and hidden lines. Backside reliefs: not modeled (drawn with hidden lines, no size printed). The printed mass is not compared: no vendor page gives a density for it.

## The generator's spec check on the inserted part (19 of 19 pass)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed casting | 1 | 1 | - | S3 2019 US p.2777 |
| PASS | width | 30 | 30.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | base leg | 43 | 43.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | upright leg | 43 | 43.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | base tab projection | 2 | 2.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | upright tab projection | 2 | 2.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | upright mounting hole diameter | 8.2 | 8.2000 | +-0.005 | S3 2019 US p.2777 |
| PASS | upright hole from heel | 30 | 30.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | upright width half left | 15 | 15.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | upright width half right | 15 | 15.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | base mounting hole diameter | 8.2 | 8.2000 | +-0.005 | S3 2019 US p.2777 |
| PASS | base hole from heel | 30 | 30.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | base width half left | 15 | 15.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | base width half right | 15 | 15.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | base toe thickness | 9 | 9.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | upright toe thickness | 9 | 9.0000 | +-0.005 | S3 2019 US p.2777 |
| PASS | rib thickness left | 4.4 | 4.4000 | +-0.005 | S3 2019 US p.2777 |
| PASS | rib thickness right | 4.4 | 4.4000 | +-0.005 | S3 2019 US p.2777 |
| PASS | cover taps explicitly omitted | yes | yes | - | S3 2019 US p.2777 |

## Pictures (ours only)

![proof-hblfs8-section.png](shots/proof-hblfs8-section.png)
![proof-hblfs8-part.png](shots/proof-hblfs8-part.png)
![proof-hblfs8-side.png](shots/proof-hblfs8-side.png)

`proof-hblfs8-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
