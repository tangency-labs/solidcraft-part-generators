# MISUMI counterbored metal washers

`misumi.wz.counterbored-washer` 0.1.0: round washers with a counterbore for a screw head. Source: MISUMI FA catalog 2019 US, pp.2316-2317. Every data row in
`data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Types | Code | Example |
| --- | --- | --- |
| `WZAB`, `WZAM`, `WZAS`, `WZABH`, `WZAMH`, `WZASH` | `<type><D>-<T>` | `WZAS15-10` |
| `TWZAB`, `TWZAM`, `TWZAS`, `TWZSB`, `TWZSM`, `TWZSS` | `<type><D>-<H>-<T>` | `TWZAB10-3.5-10` |
| `FWZASS`, `FWZAC`, `FWZAB`, `FWZAM`, `FWZAA`, `FWZAAB`, `FWZAS`, `FWZACH`, `FWZABH`, `FWZAMH`, `FWZASK`, `FWZASKB`, `FWZASKM`, `FWZASH`, `FWZSC`, `FWZSB`, `FWZSM`, `FWZSS` | `<type>-D<D>-V<V>-P<P>-H<H>-T<T>` | `FWZASS-D25-V12-P6-H5.5-T10.5` |

D is the outside diameter, V and H the diameter and the depth of the counterbore, P the hole, T the thickness. The first two groups take V and P from D.
The types with an `S` after the `Z` (`TWZSB`, `FWZSC`) are the precision grade, T +-0.01 mm; `-TKC` gives the `FWZA` types the same tolerance.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker. The printed spelling with a zero, `V12.0`, is
read and written back as `V12`.

## What is modeled

A washer that lies on z = 0 around the Z axis, with the counterbore in its upper face.

- **Printed and checked:** D, V, P, H and T, at their nominal values, and the face the counterbore opens on.
- **Left out:** the two chamfers of the outside edges. The page prints a range for them, C0.2 to 0.5.
- **Not checked:** tolerances, hardness, surface roughness, material and surface treatment.

Not built in SolidCraft yet: there are no check records and no preview.
