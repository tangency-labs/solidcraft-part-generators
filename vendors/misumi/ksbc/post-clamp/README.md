# MISUMI perpendicular post clamps

`misumi.ksbc.post-clamp` 0.1.0: split clamps that hold two posts at right angles. Source: MISUMI FA catalog 2019 US, pp.2260-2261
(one spread). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>`, for example `KSBC15` or `KLTTS15`; `ASBC15-ALW` is clear anodized.

| Type | Shape | Material and surface | D |
| --- | --- | --- | --- |
| `KSBC` / `MSBC` | equal diameters | 1018 steel, black oxide / electroless nickel | 8, 10, 12, 15, 20, 25, 30, 35 |
| `ASBC` / `SSBC` | equal diameters | 6063 aluminum, black anodize / 304 stainless | 8, 10, 12, 15, 20, 25, 30 |
| `KSLC` / `ASLC` / `SSLC` | unequal (D1 follows from D) | as above | 10, 12, 15, 20, 25, 30, 35 |
| `MSLC` | unequal | 1018 steel, electroless nickel | 12, 15, 20, 25, 30, 35 |
| `KLTTS` / `MLTTS` | T-shaped, two halves | 1018 steel | 10, 12, 15, 20, 25, 30 |
| `ALTTS` | T-shaped | 6063 aluminum | 10, 12, 15, 20, 25 |
| `SLTTS` | T-shaped | 304 stainless | 10, 12, 15, 20 |

Refused: any other D, a D the type does not offer, `ALW` on any type but `ASBC` and `ASLC`, and a code naming both bores.
`codes.txt` builds every offered code.

## What is modeled

The equal and unequal types are two bodies: the cap and the block, 2 mm apart at the first bore. The second bore lies on a crossed
axis with a 2 mm slit to the right end. The T-shaped types are two halves, W apart. Front (+z) is the face with the plain screw holes.

Not guaranteed: tap drill diameters and thread form (approximate), the screws (a property only; the D1 side screw length is not
printed), tolerances, roughness and finish.
