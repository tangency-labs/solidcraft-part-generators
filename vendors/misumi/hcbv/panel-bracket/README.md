# MISUMI panel brackets

`misumi.hcbv.panel-bracket` 0.1.0: small angle brackets that hold a panel on an aluminum extrusion with one M5 screw. Source: MISUMI FA catalog 2019 US,
p.2899 (steel, stainless steel) and p.2900 (aluminum). Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

| Part number | Material | Width x height x depth | T | In the foot | S |
| --- | --- | --- | --- | --- | --- |
| `HCBV5`, `SHCBV5` | steel, stainless | 30 x 30 x 18 | 2.3, 2 | 2 holes 5.5 mm | 10 |
| `HCBV6`, `SHCBV6` | steel, stainless | 40 x 40 x 25 | 3.2, 3 | 2 slots 6.6 mm wide | 10 |
| `HCBV8`, `SHCBV8` | steel, stainless | 50 x 50 x 35 | 3.2, 3 | 2 slots 6.6 mm wide | 15 |
| `HCBV8-45`, `SHCBV8-45` | steel, stainless | 50 x 50 x 35 | 3.2, 3 | 2 slots 6.6 mm wide | 17.5 |
| `HCBA6`, `HCBA6S`, `HCBA8` | aluminum, anodize | 35 x 25 x 25 | 4 | 2 holes 6.6 mm | 10, 12, 15 |
| `HCBAB6`, `HCBAB6S`, `HCBAB8` | aluminum, black anodize | 35 x 25 x 25 | 4 | 2 holes 6.6 mm | 10, 12, 15 |
| `HCBAL6-L`, `HCBAL6S-L`, `HCBAL8-L` | aluminum, anodize | L x 25 x 25 | 4 | 2 holes 6.6 mm | 10, 12, 15 |

- S is the distance of the mounting holes from the outside face of the upright, where the panel lies.
- `-SET` after a bracket with fixed sizes orders the screws and nuts with it: `HCBV6-SET`.
- `HCBAL`: L is 50 to 2000 mm in 1 mm steps, for example `HCBAL6-1000`. `-CTW45` cuts both ends at 45 degrees and moves the M5 holes from 12 to 20 mm
  from the ends; `-MH` adds an M5 hole in the middle. The page prints one of them, not both.
- `HCBAL5` stands in the size table only; the drawing and the examples print `HCBAL6`, and the refusal says so.

## Not made

| Part number | Missing size |
| --- | --- |
| `HCBCV5`, `6`, `8`, `8-45` and `SHCBCV` | the places of the two mounting holes along the edges A |
| `HCBR` and `HCBRB`, all sizes | the T-shaped foot that turns in the slot |
| `HCBA5`, `HCBAB5` | the two counterbored holes for M5 |
| `HCBAN6`, `HCBAN8` | the countersink for M6 and its place along the 35 mm side |

## How the brackets lie

The foot lies on z = 0 and runs along +Y, the upright stands on y = 0; the panel goes against its outside face. Brackets with fixed sizes have their width
about x = 0, `HCBAL` runs from x = 0 to x = L. With `-CTW45` the underside keeps the full length and the free edge of the upright is 25 mm shorter at each end.

## What is modeled

- **Printed and checked:** outline, T of the upright, every hole and slot with its place and size, L and the 45 degree ends.
- **Taken from the drawing, not printed:** the 4 mm of the foot of the aluminum brackets; the page prints them at the upright only.
- **Scaled from the pictures, approximate:** the bend radii of the steel brackets.
- **Drawn in the middle without a number, not checked:** the pair of slots across the width; A - 20 between them is printed and checked.
- **Read from the drawing:** that L of `-CTW45` runs over the longest edges.
- **Simplified:** M5 threads are plain holes of 5 mm; the small unlabeled rounds at the free edges and in the inside corner of the aluminum brackets are left out.
- **Not modeled:** the screws and nuts of `-SET`. **Not checked:** mass, material and surface treatment.
