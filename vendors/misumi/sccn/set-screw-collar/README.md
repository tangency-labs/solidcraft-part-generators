# MISUMI set screw shaft collars

`misumi.sccn.set-screw-collar` 0.1.0: the plain ring collars held on a shaft by two radial set screws, in the standard, wide and compact
type. Source: MISUMI FA catalog 2019 US, p.330 (standard and wide) and p.331 (compact). Every data row in `data/` cites it. Not made,
endorsed or checked by MISUMI.

## Codes

`<type><D>-<B>`, for example `SCCN12-10`: bore 12, width 10 mm. 309 codes.

| Types | Type of collar | Material | Codes |
| --- | --- | --- | --- |
| `SCCN`, `PSCCN`, `SSCCN` | standard | 1045 carbon steel black oxide, electroless nickel plated, 304 stainless steel | 50, 49, 50 |
| `SCCA`, `SCCAW`, `SCCAB` | standard | 2000 series aluminum alloy, clear and black anodize | 27, 25, 22 |
| `SCC`, `PSCC`, `SSCC` | wide, bore H7 | 1045 carbon steel black oxide, electroless nickel plated, 304 stainless steel | 29, 2, 2 |
| `SCCJ`, `PSCCJ`, `SSCCJ` | compact | 1045 carbon steel black oxide, electroless nickel plated, 304 stainless steel | 19, 16, 18 |

A code that is not offered is refused with the reason, in the same words from SolidCraft and from the checker, and names the types that
do offer the same D and B.

## What is modeled

A ring about the Z axis with its faces at z = 0 and z = B. The set screw holes are at z = B/2, toward +X and +Y.

- **Printed and checked:** B, D1, the bore inside its limits, C on the bore of both faces and on the outside of the face at z = 0; at the
  face z = B the end face diameter d1 with its 30 degree chamfer, or C on compact collars with a dash for d1, or a sharp edge on the wide
  type D 5 and D 6 (d1 = D1); two radial threads of the printed size at B/2.
- **Drawn, not dimensioned:** the 90 degrees between the two set screws. Never checked.
- **Approximate:** the tap drills under the cosmetic threads.
- **Not modeled:** the set screws, surface roughness, material and surface treatment.

## Left out

The page's footnotes and its dots do not agree everywhere. These are refused:

- `SCCA`, `SCCAW` and `SCCAB` with a starred B. The standard note prints "SCCN, PSCCN and SCCN": read as SCCN, PSCCN and SSCCN, so
  `SSCCN` is offered with a starred B.
- `PSCC` and `SSCC` with a starred B, also on the lines that have a dot for them and no other B (D 6 to D 30). Two notes say a starred B is
  not available for them. This leaves D 5 with B 8 and D 25 with B 18.
- The `KB` and `WKB` knurled knobs: separate parts.
