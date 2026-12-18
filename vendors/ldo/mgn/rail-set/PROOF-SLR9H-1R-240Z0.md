# Proof: SLR9H-1R-240Z0

Generator `ldo.mgn.rail-set` 0.1.0, solidcraft-cli 0.67.1; the part is made by generator.insert of the design parametric/ldo-mgn-set/, the way a user gets it.

Source: LDO drawing LDO-MGN9H/C rev. A, rail end view.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof SLR9H-1R-240Z0    # writes .proof/SLR9H-1R-240Z0/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 0.744 mm from ours to source exceeds tolerance 0.117 mm. Listed differences and gaps: 5.

## Outline against the drawing

Ours to source: max 0.744 mm. Catalog lines not modeled: max 0.016 mm (source to ours; 10854 samples). Leaving out 43 listed places; including them: 1.129 mm. Source to ours: 95 % within 0.012 mm, mean 0.0017 mm. The drawing's line is 0.12 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 9 | - | 9 | +0.000 | 0.005 | match | Rail end face at x = 0 |
| HR | 1 | 6.5 | - | 6.5 | +0.000 | 0.005 | match | Rail end face at x = 0 |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 58.500 mm², Iu 206.0 mm⁴, Iv 394.9 mm⁴ (exact integrals over 4 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Rail strokes of the LDO rail end view: horizontal scale from printed WR = 9 mm, vertical scale from printed HR = 6.5 mm; x/y scale ratio 1.083; half-stroke uncertainty 0.0587 mm. The overlay calibrates x and y separately from WR and HR; the reported ratio is the original artwork distortion.
2. The MGN9 and MGN12 sheets draw the same rail end view, so it cannot be to scale for both.
3. GAP: envelope-only comparison. The drawing shows the rail ball grooves and chamfers without dimensions, so they are not modeled. Every source segment outside the half-stroke bands of the four envelope lines is excluded with a circle bounding its control polygon plus half-stroke uncertainty; the unmasked and reverse distances still include them. No full-profile match is claimed.
4. The carriage is not in this section; its printed dimensions are spec rows.
5. LDO prints no masses; none are compared.

## The generator's spec check on the inserted part (106 of 106 pass)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | body count | 6 | 6 | - | S1 LDO-MGN9H/C rev. A |
| PASS | Rail length | 240 | 240.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Rail WR | 9 | 9.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Rail HR | 6.5 | 6.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 W | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail start | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail left | -4.5 | -4.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail base | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail bore diameter groups | 2 | 2 | - | S1 LDO-MGN9H/C rev. A |
| PASS | rail d diameter | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D diameter | 6 | 6.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d transverse center 0 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d transverse center 1 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d transverse center 2 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d transverse center 3 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d transverse center 4 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d transverse center 5 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d transverse center 6 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d transverse center 7 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d transverse center 8 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d transverse center 9 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d transverse center 10 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d transverse center 11 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d hole count (appearance E rule) | 12 | 12 | - | S1 LDO-MGN9H/C rev. A |
| PASS | rail d P 0 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d P 1 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d P 2 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d P 3 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d P 4 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d P 5 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d P 6 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d P 7 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d P 8 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d P 9 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail d P 10 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D transverse center 0 | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D transverse center 1 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D transverse center 2 | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D transverse center 3 | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D transverse center 4 | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D transverse center 5 | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D transverse center 6 | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D transverse center 7 | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D transverse center 8 | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D transverse center 9 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D transverse center 10 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D transverse center 11 | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D hole count (appearance E rule) | 12 | 12 | - | S1 LDO-MGN9H/C rev. A |
| PASS | rail D P 0 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D P 1 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D P 2 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D P 3 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D P 4 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D P 5 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D P 6 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D P 7 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D P 8 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D P 9 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail D P 10 | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail counterbore floor count | 12 | 12 | - | S1 LDO-MGN9H/C rev. A |
| PASS | rail h 0 | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail h 1 | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail h 2 | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail h 3 | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail h 4 | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail h 5 | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail h 6 | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail h 7 | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail h 8 | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail h 9 | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail h 10 | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | rail h 11 | 3.5 | 3.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 H | 10 | 10.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 L1 | 30.8 | 30.8000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 end start W | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 end start H | 10 | 10.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 end start join | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 end end W | 20 | 20.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 end end H | 10 | 10.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 end end join | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 mounting hole count | 4 | 4 | - | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 B | 15 | 15.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 C | 16 | 16.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 mounting corner -1,-1 | 1 | 1 | - | S1 LDO-MGN9H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 mounting corner -1,1 | 1 | 1 | - | S1 LDO-MGN9H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 mounting corner 1,-1 | 1 | 1 | - | S1 LDO-MGN9H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 mounting corner 1,1 | 1 | 1 | - | S1 LDO-MGN9H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 C margin start | 7.4 | 7.4000 | +-0.005 | S1 LDO-MGN9H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 C margin end | 7.4 | 7.4000 | +-0.005 | S1 LDO-MGN9H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 B1 left | 2.5 | 2.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 B1 right | 2.5 | 2.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 N | 5.5 | 5.5000 | +-0.005 | S1 LDO-MGN9H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 M nominal 0 | 3 | 3.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 M nominal 1 | 3 | 3.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 M nominal 2 | 3 | 3.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 M nominal 3 | 3 | 3.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 M depth 0 | 3 | 3.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 M depth 1 | 3 | 3.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 M depth 2 | 3 | 3.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 M depth 3 | 3 | 3.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 lubrication start axis count | 1 | 1 | - | appearance port present (not printed) |
| PASS | Block 1 lubrication end axis count | 1 | 1 | - | appearance port present (not printed) |
| PASS | Block 1 lubrication axis count | 2 | 2 | - | appearance ports present (not printed) |
| PASS | Block 1 L | 39.9 | 39.9000 | +-0.005 | S1 LDO-MGN9H/C rev. A |
| PASS | Block 1 seal lip start join | 0 | 0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A; lip adjoining the end region |
| PASS | Block 1 seal lip end join | 0 | -0.0000 | +-0.005 | S1 LDO-MGN9H/C rev. A; lip adjoining the end region |

## Pictures (ours only)

![proof-slr9h-1r-240z0-section.png](shots/proof-slr9h-1r-240z0-section.png)
![proof-slr9h-1r-240z0-part.png](shots/proof-slr9h-1r-240z0-part.png)
![proof-slr9h-1r-240z0-end.png](shots/proof-slr9h-1r-240z0-end.png)

`proof-slr9h-1r-240z0-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
