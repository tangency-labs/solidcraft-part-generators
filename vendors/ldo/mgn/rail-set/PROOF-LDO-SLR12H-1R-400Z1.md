# Proof: LDO-SLR12H-1R-400Z1

Generator `ldo.mgn.rail-set` 0.1.0, solidcraft-cli 0.67.1; the part is made by generator.insert of the design parametric/ldo-mgn-set/, the way a user gets it.

Source: LDO drawing LDO-MGN12H/C rev. A, rail end view.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof LDO-SLR12H-1R-400Z1    # writes .proof/LDO-SLR12H-1R-400Z1/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 0.958 mm from ours to source exceeds tolerance 0.151 mm. Listed differences and gaps: 5.

## Outline against the drawing

Ours to source: max 0.958 mm. Catalog lines not modeled: max 0.020 mm (source to ours; 10854 samples). Leaving out 43 listed places; including them: 1.505 mm. Source to ours: 95 % within 0.015 mm, mean 0.0020 mm. The drawing's line is 0.15 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| WR | 1 | 12 | - | 12 | +0.000 | 0.005 | match | Rail end face at x = 0 |
| HR | 1 | 8 | - | 8 | +0.000 | 0.005 | match | Rail end face at x = 0 |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 96.000 mm², Iu 512.0 mm⁴, Iv 1152.0 mm⁴ (exact integrals over 4 lines and 0 arcs of the end face).

## Differences and gaps (none hidden)

1. Rail strokes of the LDO rail end view: horizontal scale from printed WR = 12 mm, vertical scale from printed HR = 8 mm; x/y scale ratio 1.000; half-stroke uncertainty 0.0753 mm. The overlay calibrates x and y separately from WR and HR; the reported ratio is the original artwork distortion.
2. The MGN9 and MGN12 sheets draw the same rail end view, so it cannot be to scale for both.
3. GAP: envelope-only comparison. The drawing shows the rail ball grooves and chamfers without dimensions, so they are not modeled. Every source segment outside the half-stroke bands of the four envelope lines is excluded with a circle bounding its control polygon plus half-stroke uncertainty; the unmasked and reverse distances still include them. No full-profile match is claimed.
4. The carriage is not in this section; its printed dimensions are spec rows.
5. LDO prints no masses; none are compared.

## The generator's spec check on the inserted part (126 of 126 pass)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | body count | 6 | 6 | - | S2 LDO-MGN12H/C rev. A |
| PASS | Rail length | 400 | 400.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Rail WR | 12 | 12.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Rail HR | 8 | 8.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 W | 27 | 27.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail start | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail left | -6 | -6.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail base | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail bore diameter groups | 2 | 2 | - | S2 LDO-MGN12H/C rev. A |
| PASS | rail d diameter | 3.5 | 3.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D diameter | 6 | 6.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 0 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 1 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 2 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 3 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 4 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 5 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 6 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 7 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 8 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 9 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 10 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 11 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 12 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 13 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 14 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d transverse center 15 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d hole count (appearance E rule) | 16 | 16 | - | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 0 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 1 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 2 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 3 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 4 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 5 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 6 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 7 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 8 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 9 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 10 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 11 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 12 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 13 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail d P 14 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 0 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 1 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 2 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 3 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 4 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 5 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 6 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 7 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 8 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 9 | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 10 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 11 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 12 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 13 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 14 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D transverse center 15 | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D hole count (appearance E rule) | 16 | 16 | - | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 0 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 1 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 2 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 3 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 4 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 5 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 6 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 7 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 8 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 9 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 10 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 11 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 12 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 13 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail D P 14 | 25 | 25.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail counterbore floor count | 16 | 16 | - | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 0 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 1 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 2 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 3 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 4 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 5 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 6 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 7 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 8 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 9 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 10 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 11 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 12 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 13 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 14 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | rail h 15 | 4.5 | 4.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 H | 13 | 13.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 L1 | 31.8 | 31.8000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 end start W | 27 | 27.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 end start H | 13 | 13.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 end start join | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 end end W | 27 | 27.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 end end H | 13 | 13.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 end end join | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 mounting hole count | 4 | 4 | - | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 B | 20 | 20.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 C | 20 | 20.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 mounting corner -1,-1 | 1 | 1 | - | S2 LDO-MGN12H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 mounting corner -1,1 | 1 | 1 | - | S2 LDO-MGN12H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 mounting corner 1,-1 | 1 | 1 | - | S2 LDO-MGN12H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 mounting corner 1,1 | 1 | 1 | - | S2 LDO-MGN12H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 C margin start | 5.9 | 5.9000 | +-0.005 | S2 LDO-MGN12H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 C margin end | 5.9 | 5.9000 | +-0.005 | S2 LDO-MGN12H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 B1 left | 3.5 | 3.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 B1 right | 3.5 | 3.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 N | 7.5 | 7.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A; derived: block and holes centered on the rail |
| PASS | Block 1 M nominal 0 | 3 | 3.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 M nominal 1 | 3 | 3.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 M nominal 2 | 3 | 3.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 M nominal 3 | 3 | 3.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 M depth 0 | 3.5 | 3.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 M depth 1 | 3.5 | 3.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 M depth 2 | 3.5 | 3.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 M depth 3 | 3.5 | 3.5000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 lubrication start axis count | 1 | 1 | - | appearance port present (not printed) |
| PASS | Block 1 lubrication end axis count | 1 | 1 | - | appearance port present (not printed) |
| PASS | Block 1 lubrication axis count | 2 | 2 | - | appearance ports present (not printed) |
| PASS | Block 1 L | 45.4 | 45.4000 | +-0.005 | S2 LDO-MGN12H/C rev. A |
| PASS | Block 1 seal lip start join | 0 | 0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A; lip adjoining the end region |
| PASS | Block 1 seal lip end join | 0 | -0.0000 | +-0.005 | S2 LDO-MGN12H/C rev. A; lip adjoining the end region |

## Pictures (ours only)

![proof-ldo-slr12h-1r-400z1-section.png](shots/proof-ldo-slr12h-1r-400z1-section.png)
![proof-ldo-slr12h-1r-400z1-part.png](shots/proof-ldo-slr12h-1r-400z1-part.png)
![proof-ldo-slr12h-1r-400z1-end.png](shots/proof-ldo-slr12h-1r-400z1-end.png)

`proof-ldo-slr12h-1r-400z1-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
