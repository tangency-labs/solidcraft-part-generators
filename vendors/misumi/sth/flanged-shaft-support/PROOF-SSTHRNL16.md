# Proof: SSTHRNL16

Generator `misumi.sth.flanged-shaft-support` 0.1.0, solidcraft-cli 0.57.0; the part is made by generator.insert of the design parametric/sth-thick-round/, the way a user gets it.

Source: MISUMI 2019 US p.296, flange front schematic.

This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made on your own computer from the public catalog (it is never committed or uploaded):

```
SC_CLI=<solidcraft-cli> tools/proof SSTHRNL16    # writes .proof/SSTHRNL16/proof.pdf (pip install -r requirements-proof.txt; a Chromium)
```

**Verdict.** NOT all matching: outline distance 2.187 mm from ours to source exceeds tolerance 0.738 mm. Declared gaps (shown, not counted as matching): bore surface roughness; mounting face surface roughness; general surface roughness; bore perpendicularity diameter; support material; support surface. Listed differences and gaps: 7.

## Outline against the drawing

Ours to source: max 2.187 mm. Catalog lines not modeled: max 3.632 mm (source to ours; 5628 samples). Source to ours: 95 % within 3.630 mm, mean 1.7097 mm. The drawing's line is 0.74 mm wide; every point of ours must be within that width of the source.

## Dimension by dimension

| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |
|---|---|---|---|---|---|---|---|---|
| Flange H Y | 1 | 50 | - | 50 | -0.000 | 0.005 | match | Printed envelope; shared schematic is diagnostic only |
| Flange H Z | 1 | 50 | - | 50 | -0.000 | 0.005 | match | Printed envelope; shared schematic is diagnostic only |
| Flange Y minimum from shaft axis | 1 | -25 | - | -25 | +0.000 | 0.005 | match | MISUMI 2019 US p.296; derived signed H/2 from printed centered envelope |
| Flange Y maximum from shaft axis | 1 | 25 | - | 25 | -0.000 | 0.005 | match | MISUMI 2019 US p.296; derived signed H/2 from printed centered envelope |
| Flange Z minimum from shaft axis | 1 | -25 | - | -25 | +0.000 | 0.005 | match | MISUMI 2019 US p.296; derived signed H/2 from printed centered envelope |
| Flange Z maximum from shaft axis | 1 | 25 | - | 25 | -0.000 | 0.005 | match | MISUMI 2019 US p.296; derived signed H/2 from printed centered envelope |
| Mounting hole count | 1 | 4 | - | 4 | +0.000 | 0 | match | MISUMI 2019 US p.296; printed 4-hole pattern; closed noncentral section loops |
| Bore D H7 (limit midpoint) | 1 | 16.009 | - | 16 | -0.009 | 0.009 | match | MISUMI 2019 US p.296; printed limits 16 to 16.018 mm; reference is the derived limit midpoint, not a printed nominal; 1e-6 mm measurement allowance. Closed central section loop only. |
| Mounting hole 1 diameter | 1 | 5.5 | - | 5.5 | -0.000 | 0.005 | match | MISUMI 2019 US p.296; section edge measurement |
| Mounting hole 2 diameter | 1 | 5.5 | - | 5.5 | -0.000 | 0.005 | match | MISUMI 2019 US p.296; section edge measurement |
| Mounting hole 3 diameter | 1 | 5.5 | - | 5.5 | +0.000 | 0.005 | match | MISUMI 2019 US p.296; section edge measurement |
| Mounting hole 4 diameter | 1 | 5.5 | - | 5.5 | +0.000 | 0.005 | match | MISUMI 2019 US p.296; section edge measurement |
| Mounting hole 1 radial coordinate | 1 | 20 | - | 20 | +0.000 | 0.005 | match | MISUMI 2019 US p.296; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 1 centerline coordinate | 1 | 0 | - | 0 | +0.000 | 0.005 | match | MISUMI 2019 US p.296; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 2 radial coordinate | 1 | -20 | - | -20 | +0.000 | 0.005 | match | MISUMI 2019 US p.296; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 2 centerline coordinate | 1 | 0 | - | 0 | +0.000 | 0.005 | match | MISUMI 2019 US p.296; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 3 radial coordinate | 1 | 20 | - | 20 | +0.000 | 0.005 | match | MISUMI 2019 US p.296; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 3 centerline coordinate | 1 | 0 | - | -0 | -0.000 | 0.005 | match | MISUMI 2019 US p.296; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 4 radial coordinate | 1 | -20 | - | -20 | +0.000 | 0.005 | match | MISUMI 2019 US p.296; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting hole 4 centerline coordinate | 1 | 0 | - | -0 | -0.000 | 0.005 | match | MISUMI 2019 US p.296; derived signed P/2 and printed pattern centerline relative to the shaft axis; section circle center |
| Mounting pitch P Y | 1 | 40 | - | 40 | +0.000 | 0.005 | match | MISUMI 2019 US p.296; opposing hole centers |
| Mounting pitch P Z | 1 | 40 | - | 40 | +0.000 | 0.005 | match | MISUMI 2019 US p.296; opposing hole centers |

Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked.

## Independent checks: published values the model was not built from

| Quantity | Published | Ours | Diff | Tolerance | Result | How |
|---|---|---|---|---|---|---|

Section of the inserted part: area 1667.400 mm², Iu 284392.9 mm⁴, Iv 284392.9 mm⁴ (exact integrals over 0 lines and 6 arcs of the end face).

## Differences and gaps (none hidden)

1. Shared front schematic: horizontal scale from printed H; vertical scale from printed P and opposing mounting-hole centers. X/Y scale ratio: 1.150021; scales 0.881580, 0.766578 pt/mm. No back-solving or anisotropic correction.
2. Half-stroke uncertainty at the mean scale: 0.368897 mm. Unequal scales report schematic distortion; the model follows printed dimensions.
3. DECLARED GAP: outline comparison is diagnostic. Shared schematic circle ratios do not describe every size; no drawing-match claim is made.
4. Front face at X=0 excludes the sleeve silhouette. The schematic includes sleeve and set-screw detail behind that face; these are not section edges.
5. Long sleeves and tapped mounting reuse the front schematic for envelope diagnosis only. Axial details require separate side overlays.
6. Set-screw taps and supplied screws are omitted; thread helices are not modeled. Independent spec rows retain their runtime GAP status.
7. No printed mass or density is available; no mass comparison is claimed.

## The generator's spec check on the inserted part (62 of 62 pass, 6 declared gaps)

| | Check | Spec | Got | Tol | Source |
|---|---|---|---|---|---|
| PASS | one closed body | 1 | 1 | - | S296 p.296 |
| PASS | length | 48 | 48.0000 | +-0.005 | S296 p.296 |
| PASS | flange diameter Y | 50 | 50.0000 | +-0.005 | S296 p.296 |
| PASS | flange diameter Z | 50 | 50.0000 | +-0.005 | S296 p.296 |
| PASS | flange Y minimum from shaft axis | -25 | -25.0000 | +-0.005 | S296 p.296 |
| PASS | flange Y maximum from shaft axis | 25 | 25.0000 | +-0.005 | S296 p.296 |
| PASS | flange Z minimum from shaft axis | -25 | -25.0000 | +-0.005 | S296 p.296 |
| PASS | flange Z maximum from shaft axis | 25 | 25.0000 | +-0.005 | S296 p.296 |
| PASS | flange thickness T | 6 | 6.0000 | +-0.005 | S296 p.296 |
| PASS | mounting face X | 0 | 0.0000 | +-0.005 | S296 p.296 |
| PASS | flange cylindrical diameter H | 50 | 50.0000 | +-0.005 | S296 p.296 |
| PASS | sleeve diameter D1 | 28 | 28.0000 | +-0.005 | S296 p.296 |
| PASS | sleeve wall N | 6 | 6.0000 | +-0.005 | S296 p.296 |
| PASS | H7 bore nominal | 16 | 16.0000 | +.018/0 | S296 p.296 |
| PASS | mounting hole count | 4 | 4 | - | S296 p.296 |
| PASS | mounting hole 1 | 5.5 | 5.5000 | +-0.005 | S296 p.296 |
| PASS | mounting hole 2 | 5.5 | 5.5000 | +-0.005 | S296 p.296 |
| PASS | mounting hole 3 | 5.5 | 5.5000 | +-0.005 | S296 p.296 |
| PASS | mounting hole 4 | 5.5 | 5.5000 | +-0.005 | S296 p.296 |
| PASS | mounting hole 1 radial coordinate | 20 | 20.0000 | +-0.005 | S296 p.296 |
| PASS | mounting hole 1 centerline coordinate | 0 | 0.0000 | +-0.005 | S296 p.296 |
| PASS | mounting hole 2 radial coordinate | -20 | -20.0000 | +-0.005 | S296 p.296 |
| PASS | mounting hole 2 centerline coordinate | 0 | 0.0000 | +-0.005 | S296 p.296 |
| PASS | mounting hole 3 radial coordinate | 20 | 20.0000 | +-0.005 | S296 p.296 |
| PASS | mounting hole 3 centerline coordinate | 0 | -0.0000 | +-0.005 | S296 p.296 |
| PASS | mounting hole 4 radial coordinate | -20 | -20.0000 | +-0.005 | S296 p.296 |
| PASS | mounting hole 4 centerline coordinate | 0 | -0.0000 | +-0.005 | S296 p.296 |
| PASS | mounting pitch Y P | 40 | 40.0000 | +-0.005 | S296 p.296 |
| PASS | mounting pitch Z P | 40 | 40.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw tap count | 4 | 4 | - | S296 p.296 |
| PASS | set-screw 1.1 diameter M | 4 | 4.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw 1.1 station | 16 | 16.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw 1.1 direction X | 0 | 0.0000 | +-1e-06 | S296 p.296 |
| PASS | set-screw 1.1 direction Y | -0.7071 | -0.7071 | +-1e-06 | S296 p.296 |
| PASS | set-screw 1.1 direction Z | 0.7071 | 0.7071 | +-1e-06 | S296 p.296 |
| PASS | set-screw 1.1 radial axis offset | 0 | 0.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw 1.2 diameter M | 4 | 4.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw 1.2 station | 16 | 16.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw 1.2 direction X | 0 | 0.0000 | +-1e-06 | S296 p.296 |
| PASS | set-screw 1.2 direction Y | -0.7071 | -0.7071 | +-1e-06 | S296 p.296 |
| PASS | set-screw 1.2 direction Z | -0.7071 | -0.7071 | +-1e-06 | S296 p.296 |
| PASS | set-screw 1.2 radial axis offset | 0 | 0.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw angular separation | 90 | 90.0000 | +-0.0001 | S296 p.296 |
| PASS | set-screw 2.1 diameter M | 4 | 4.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw 2.1 station | 32 | 32.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw 2.1 direction X | 0 | 0.0000 | +-1e-06 | S296 p.296 |
| PASS | set-screw 2.1 direction Y | -0.7071 | -0.7071 | +-1e-06 | S296 p.296 |
| PASS | set-screw 2.1 direction Z | 0.7071 | 0.7071 | +-1e-06 | S296 p.296 |
| PASS | set-screw 2.1 radial axis offset | 0 | 0.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw 2.2 diameter M | 4 | 4.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw 2.2 station | 32 | 32.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw 2.2 direction X | 0 | 0.0000 | +-1e-06 | S296 p.296 |
| PASS | set-screw 2.2 direction Y | -0.7071 | -0.7071 | +-1e-06 | S296 p.296 |
| PASS | set-screw 2.2 direction Z | -0.7071 | -0.7071 | +-1e-06 | S296 p.296 |
| PASS | set-screw 2.2 radial axis offset | 0 | 0.0000 | +-0.005 | S296 p.296 |
| PASS | second set-screw angular separation | 90 | 90.0000 | +-0.0001 | S296 p.296 |
| PASS | set-screw axial station l1 | 16 | 16.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw thread M | 4 | 4.0000 | +-0.005 | S296 p.296 |
| PASS | second set-screw axial station | 32 | 32.0000 | +-0.005 | S296 p.296 |
| PASS | set-screw axial station spacing l1 | 16 | 16.0000 | +-0.005 | S296 p.296 |
| GAP | bore surface roughness | 1.6 | - | - | S296 p.296 |
| GAP | mounting face surface roughness | 1.6 | - | - | S296 p.296 |
| GAP | general surface roughness | 6.3 | - | - | S296 p.296 |
| GAP | bore perpendicularity diameter | 0.02 | - | - | S296 p.296 |
| GAP | support material | 304 stainless steel | - | - | S296 p.296 |
| GAP | support surface | NONE | - | - | S296 p.296 |
| PASS | sleeve projection L1-T | 42 | 42.0000 | +-0.01 | S296 p.296 |
| PASS | sleeve end from mounting face L1 | 48 | 48.0000 | +-0.005 | S296 p.296 |

## Pictures (ours only)

![proof-ssthrnl16-section.png](shots/proof-ssthrnl16-section.png)
![proof-ssthrnl16-part.png](shots/proof-ssthrnl16-part.png)

`proof-ssthrnl16-section.png`: the end face of the inserted part from its exact edges. The others: SolidCraft's own renderer.
