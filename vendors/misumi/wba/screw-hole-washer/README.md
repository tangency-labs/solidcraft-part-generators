# MISUMI metal washers with screw holes

`misumi.wba.screw-hole-washer` 0.1.0: round washers with a center hole and four holes for M3, M4 or M5 screws around it. Source: MISUMI FA catalog 2019 US,
p.2319. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-V<V>-Q<Q>-T<T>`, for example `WBAB30-V8-Q18-T3`: D 30, center hole 8, screw holes on a circle of 18, 3 mm thick.

| Type | Material | Surface |
| --- | --- | --- |
| `WBAC` | 1045 carbon steel | none printed |
| `WBAB` | 1045 carbon steel | black oxide |
| `WBAM` | 1045 carbon steel | electroless nickel |
| `WBAA` | 2017 aluminum alloy | clear anodize |
| `WBAS` | 304 stainless steel | none printed |

The screw holes d follow from D: 3.5 mm for D 20 and 25, 4.5 mm for D 30 to 40, 5.5 mm for D 50 and 60. `-FC<depth>` makes the center hole blind:
`WBAS40-V10-Q25-T10-FC3`.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker.

## What is modeled

A washer that lies on z = 0 around the Z axis. A blind center hole opens on the upper face; the screw holes always go through.

- **Printed and checked:** D, V, Q, T, d and FC, at their nominal values.
- **Measured from the drawing:** the four screw holes stand 45 degrees from the center lines.
- **Left out:** the two chamfers of the outside edges, printed as a range (C0.2 to 0.5), and the R0.5 in the corner of a blind hole.
- **Not checked:** tolerances, surface roughness, material and surface treatment.

Not built in SolidCraft yet: there are no check records and no preview.
