# MISUMI extruded brackets for 8-45 extrusions

`misumi.hblts845.extruded-bracket` 0.1.1: aluminum brackets for the HFS8-45 series (slot 10). Source: MISUMI FA catalog 2019 US,
p.2820 and p.2821. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Code | Legs x width x thickness | Holes | Alterations |
| --- | --- | --- | --- |
| `HBLTSW8` | 85 x 30 x 9 | 2 of dia 9 in each leg, in line | none |
| `HBLDSWT8-45` | 90 x 39 x 9, closed triangle | 2 counterbored holes for M8 in each leg, each with an access bore through the diagonal | SET, SST, SEU, SSU, SEP, SSP, SEC |
| `HBLTS845-6L`, `HBLTS845-6R` | 51 x 35 x 9 | 1 of dia 6.6 in each leg | none |
| `NBLTD8-45` | 51 x 75 x 9 | 2 of dia 9 in each leg, side by side | SET, SST, SEU, SSU, SEP, SSP, SEC |
| `HBLTD8-45` | 51 x 75 x 9 | as `NBLTD8-45` (one drawing), anodized all over | C, SET, SST, SEU, SSU, SEP, SSP, SEC |
| `HBLUD8-45` | 80 x 75 x 14 | 2 of dia 9 in each leg, side by side | C, SET, SST, SEU, SSU, SEP, SSP, SEC |

One alteration per code, for example `HBLUD8-45-C`. A code that lacks a hyphen or the `-45` is refused with the code it stands for;
`HBLTS845` alone is refused with both hands. `HBLTDW8-45` and `HBLUDW8-45`, on the same spread, are not made.

## Left and right

Stand at the inside of the corner with the foot pointing toward you. On `HBLTS845-6L` the upright hole is 10 mm from your left side
face, on `HBLTS845-6R` from your right. The foot hole is in the middle.

## What is modeled

Printed and checked: leg lengths, width, leg thickness, hole positions and printed diameters, the screw boss hole, and on
`HBLDSWT8-45` the counterbore floor, tabs and rounds. Not printed, scaled from the figure and marked approximate: the screw boss,
cavity walls, diagonal web, the slots of `HBLUD8-45`, and the diagonal wall, holes and access bores of `HBLDSWT8-45`. Cover taps and screw
sets are stated in the properties only.
