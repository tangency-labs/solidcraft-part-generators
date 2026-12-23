# MISUMI timing belt fittings (belt clamps)

`TBCS` (p.1450) and `TBCR` (p.1451) from MISUMI's 2019 US catalog. Every data row in `data/` cites its source in `sources.toml`.
No MISUMI CAD or images are included.

**The clamping face of these models is flat.** The catalog prints no tooth form, so the teeth are not drawn: the toothed plate is a
flat plate whose face sits at the tooth tips. Use the models for outline, holes and thickness, not for printing a clamp that must
grip a belt.

## Codes

`<type>-<belt type><belt nominal width>`, for example `TBCS-XL025` or `TBCR-S8M300`.

| Type | What it is | Belt types | Holes per plate | Codes |
| --- | --- | --- | --- | --- |
| `TBCS` | toothed rack and flat support plate, with screws and nuts | MXL XL L H S2M S3M S5M S8M T5 T10 | 6 or 8 | 35 |
| `TBCR` | one short toothed plate | XL L H S3M S5M S8M T5 T10 | 4 or 6 | 30 |

All holes are plain through holes. Both `TBCS` plates have the same holes; neither has threads or counterbores. `MXL025` is for
belt MXL019. An `S_M` fitting can be used with a `P_M` belt. There is **no 2GT or 3GT fitting**: `S2M` and `S3M` have the same
pitch and another tooth form and are not interchangeable.

## What is modeled

- A along X (the belt), B along Y, thickness along Z. The toothed plate runs from z = 0 (back face) to z = T.
- `TBCS`: the support plate lies on the tooth face, z = T1 to T1 + T2 (appearance: no assembled position is printed).
- Printed and checked: A, B, T1, T2 or T, the number of holes, L, L/2 or L/3, P and d.
- Not modeled: teeth, screws, nuts, the belt, edge breaks.

Not made, endorsed or checked by MISUMI.
