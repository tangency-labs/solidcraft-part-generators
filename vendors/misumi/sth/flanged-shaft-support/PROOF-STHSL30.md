# Proof: STHSL30

Generator `misumi.sth.flanged-shaft-support` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/sth-square/, the way a user gets it.

Source: MISUMI 2019 US p.294, flange front schematic.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof STHSL30    # writes .proof/STHSL30/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 2.969 mm from ours to source exceeds tolerance 0.958 mm. Declared gaps (shown, not counted as matching): bore surface roughness; mounting face surface roughness; general surface roughness; bore perpendicularity diameter; support material; support surface. Listed differences and gaps: 7.

## Outline against the drawing

Ours to source: max 2.969 mm. Catalog lines not modeled: max 4.396 mm (source to ours; 6432 samples). Source to ours: 95 % within 4.366 mm, mean 1.8203 mm. The drawing's line is 0.96 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| Flange H Y | 1 | 66 | - | 66 | +0.000 | 0.005 | match | Printed envelope; shared schematic is diagnostic only |
| Flange H Z | 1 | 66 | - | 66 | +0.000 | 0.005 | match | Printed envelope; shared schematic is diagnostic only |
| Flange Y minimum from shaft axis | 1 | -33 | - | -33 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; derived signed H/2 from printed centered envelope |
| Flange Y maximum from shaft axis | 1 | 33 | - | 33 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; derived signed H/2 from printed centered envelope |
| Flange Z minimum from shaft axis | 1 | -33 | - | -33 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; derived signed H/2 from printed centered envelope |
| Flange Z maximum from shaft axis | 1 | 33 | - | 33 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; derived signed H/2 from printed centered envelope |
| Mounting hole count | 1 | 4 | - | 4 | +0.000 | 0 | match | MISUMI 2019 US p.294; printed 4-hole pattern; closed noncentral section loops |
| Bore D H7 (limit midpoint) | 1 | 30.0105 | - | 30 | -0.010 | 0.011 | match | MISUMI 2019 US p.294; printed limits 30 to 30.021 mm; reference is the derived limit midpoint, not a printed nominal; 1e-6 mm measurement allowance. Closed central section loop only. |
| Mounting hole 1 diameter | 1 | 6.6 | - | 6.6 | -0.000 | 0.005 | match | MISUMI 2019 US p.294; section edge measurement |
| Mounting hole 2 diameter | 1 | 6.6 | - | 6.6 | -0.000 | 0.005 | match | MISUMI 2019 US p.294; section edge measurement |
| Mounting hole 3 diameter | 1 | 6.6 | - | 6.6 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; section edge measurement |
| Mounting hole 4 diameter | 1 | 6.6 | - | 6.6 | -0.000 | 0.005 | match | MISUMI 2019 US p.294; section edge measurement |
| Mounting hole 1 radial coordinate | 1 | 26 | - | 26 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 1 centerline coordinate | 1 | 0 | - | 0 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 2 radial coordinate | 1 | -26 | - | -26 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 2 centerline coordinate | 1 | 0 | - | 0 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 3 radial coordinate | 1 | 26 | - | 26 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 3 centerline coordinate | 1 | 0 | - | 0 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 4 radial coordinate | 1 | -26 | - | -26 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 4 centerline coordinate | 1 | 0 | - | 0 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting pitch P Y | 1 | 52 | - | 52 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; opposing hole centers |
| Mounting pitch P Z | 1 | 52 | - | 52 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; opposing hole centers |
| Square flange K Y+Z | 1 | 52 | - | 52 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; opposite straight section edges |
| Square flange K Y-Z | 1 | 52 | - | 52 | +0.000 | 0.005 | match | MISUMI 2019 US p.294; opposite straight section edges |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 1801.076 mm², Iu 488172.7 mm⁴, Iv 488172.7 mm⁴ (exact integrals over 4 lines and 9 arcs of the end face).

## Differences and gaps (none hidden)

1. Shared front schematic: horizontal scale from printed H; vertical scale from printed P and opposing mounting-hole centers. X/Y scale ratio: 1.136960; scales 0.629742, 0.553883 pt/mm. No back-solving or anisotropic correction.
2. Half-stroke uncertainty at the mean scale: 0.479037 mm. Unequal scales report schematic distortion; the model follows printed dimensions.
3. DECLARED GAP: outline comparison is diagnostic. Shared schematic circle ratios do not describe every size; no drawing-match claim is made.
4. Front face at X=0 excludes the sleeve silhouette. The schematic includes sleeve and set-screw detail behind that face; these are not section edges.
5. Long sleeves and tapped mounting reuse the front schematic for envelope diagnosis only. Axial details require separate side overlays.
6. Set-screw taps and supplied screws are omitted; thread helices are not modeled. Independent spec rows retain their runtime GAP status.
7. No printed mass or density is available; no mass comparison is claimed.

## The generator's spec check on the inserted part (64 of 64 pass, 6 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed body | 1 | 1 | - | S294 p.294 |
| PASS | length | 57 | 57.0000 | +-0.005 | S294 p.294 |
| PASS | flange diameter Y | 66 | 66.0000 | +-0.005 | S294 p.294 |
| PASS | flange diameter Z | 66 | 66.0000 | +-0.005 | S294 p.294 |
| PASS | flange Y minimum from shaft axis | -33 | -33.0000 | +-0.005 | S294 p.294 |
| PASS | flange Y maximum from shaft axis | 33 | 33.0000 | +-0.005 | S294 p.294 |
| PASS | flange Z minimum from shaft axis | -33 | -33.0000 | +-0.005 | S294 p.294 |
| PASS | flange Z maximum from shaft axis | 33 | 33.0000 | +-0.005 | S294 p.294 |
| PASS | flange thickness T | 10 | 10.0000 | +-0.005 | S294 p.294 |
| PASS | mounting face X | 0 | -0.0000 | +-0.005 | S294 p.294 |
| PASS | flange cylindrical diameter H | 66 | 66.0000 | +-0.005 | S294 p.294 |
| PASS | sleeve diameter D1 | 38 | 38.0000 | +-0.005 | S294 p.294 |
| PASS | sleeve wall N | 4 | 4.0000 | +-0.005 | S294 p.294 |
| PASS | H7 bore nominal | 30 | 30.0000 | +.021/0 | S294 p.294 |
| PASS | mounting hole count | 4 | 4 | - | S294 p.294 |
| PASS | mounting hole 1 | 6.6 | 6.6000 | +-0.005 | S294 p.294 |
| PASS | mounting hole 2 | 6.6 | 6.6000 | +-0.005 | S294 p.294 |
| PASS | mounting hole 3 | 6.6 | 6.6000 | +-0.005 | S294 p.294 |
| PASS | mounting hole 4 | 6.6 | 6.6000 | +-0.005 | S294 p.294 |
| PASS | mounting hole 1 radial coordinate | 26 | 26.0000 | +-0.005 | S294 p.294 |
| PASS | mounting hole 1 centerline coordinate | 0 | 0.0000 | +-0.005 | S294 p.294 |
| PASS | mounting hole 2 radial coordinate | -26 | -26.0000 | +-0.005 | S294 p.294 |
| PASS | mounting hole 2 centerline coordinate | 0 | 0.0000 | +-0.005 | S294 p.294 |
| PASS | mounting hole 3 radial coordinate | 26 | 26.0000 | +-0.005 | S294 p.294 |
| PASS | mounting hole 3 centerline coordinate | 0 | 0.0000 | +-0.005 | S294 p.294 |
| PASS | mounting hole 4 radial coordinate | -26 | -26.0000 | +-0.005 | S294 p.294 |
| PASS | mounting hole 4 centerline coordinate | 0 | 0.0000 | +-0.005 | S294 p.294 |
| PASS | mounting pitch Y P | 52 | 52.0000 | +-0.005 | S294 p.294 |
| PASS | mounting pitch Z P | 52 | 52.0000 | +-0.005 | S294 p.294 |
| PASS | square flange width K | 52 | 52.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw tap count | 4 | 4 | - | S294 p.294 |
| PASS | set-screw 1.1 diameter M | 6 | 6.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw 1.1 station | 19 | 19.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw 1.1 direction X | 0 | 0.0000 | +-1e-06 | S294 p.294 |
| PASS | set-screw 1.1 direction Y | -0.7071 | -0.7071 | +-1e-06 | S294 p.294 |
| PASS | set-screw 1.1 direction Z | 0.7071 | 0.7071 | +-1e-06 | S294 p.294 |
| PASS | set-screw 1.1 radial axis offset | 0 | 0.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw 1.2 diameter M | 6 | 6.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw 1.2 station | 19 | 19.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw 1.2 direction X | 0 | 0.0000 | +-1e-06 | S294 p.294 |
| PASS | set-screw 1.2 direction Y | -0.7071 | -0.7071 | +-1e-06 | S294 p.294 |
| PASS | set-screw 1.2 direction Z | -0.7071 | -0.7071 | +-1e-06 | S294 p.294 |
| PASS | set-screw 1.2 radial axis offset | 0 | 0.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw angular separation | 90 | 90.0000 | +-0.0001 | S294 p.294 |
| PASS | set-screw 2.1 diameter M | 6 | 6.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw 2.1 station | 38 | 38.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw 2.1 direction X | 0 | 0.0000 | +-1e-06 | S294 p.294 |
| PASS | set-screw 2.1 direction Y | -0.7071 | -0.7071 | +-1e-06 | S294 p.294 |
| PASS | set-screw 2.1 direction Z | 0.7071 | 0.7071 | +-1e-06 | S294 p.294 |
| PASS | set-screw 2.1 radial axis offset | 0 | 0.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw 2.2 diameter M | 6 | 6.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw 2.2 station | 38 | 38.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw 2.2 direction X | 0 | 0.0000 | +-1e-06 | S294 p.294 |
| PASS | set-screw 2.2 direction Y | -0.7071 | -0.7071 | +-1e-06 | S294 p.294 |
| PASS | set-screw 2.2 direction Z | -0.7071 | -0.7071 | +-1e-06 | S294 p.294 |
| PASS | set-screw 2.2 radial axis offset | 0 | 0.0000 | +-0.005 | S294 p.294 |
| PASS | second set-screw angular separation | 90 | 90.0000 | +-0.0001 | S294 p.294 |
| PASS | set-screw axial station l1 | 19 | 19.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw thread M | 6 | 6.0000 | +-0.005 | S294 p.294 |
| PASS | second set-screw axial station | 38 | 38.0000 | +-0.005 | S294 p.294 |
| PASS | set-screw axial station spacing l1 | 19 | 19.0000 | +-0.005 | S294 p.294 |
| GAP | bore surface roughness | 1.6 | - | - | S294 p.294 |
| GAP | mounting face surface roughness | 1.6 | - | - | S294 p.294 |
| GAP | general surface roughness | 6.3 | - | - | S294 p.294 |
| GAP | bore perpendicularity diameter | 0.02 | - | - | S294 p.294 |
| GAP | support material | 1018 carbon steel or equivalent | - | - | S294 p.294 |
| GAP | support surface | Electroless nickel plating | - | - | S294 p.294 |
| PASS | sleeve projection L1-T | 47 | 47.0000 | +-0.01 | S294 p.294 |
| PASS | sleeve end from mounting face L1 | 57 | 57.0000 | +-0.005 | S294 p.294 |
| PASS | square flange width K Y-Z | 52 | 52.0000 | +-0.005 | S294 p.294 |

## Pictures (ours only)

![proof-sthsl30-section.png](shots/proof-sthsl30-section.png)
![proof-sthsl30-part.png](shots/proof-sthsl30-part.png)

`proof-sthsl30-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
