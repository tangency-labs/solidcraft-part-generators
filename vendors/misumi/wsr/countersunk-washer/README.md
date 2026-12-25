# MISUMI countersunk metal washers

`misumi.wsr.countersunk-washer` 0.1.0: round washers with a 90 degree countersink for a flat head screw. Source: MISUMI FA catalog 2019 US, p.2319. Every data
row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Types | Code | Example |
| --- | --- | --- |
| `WSRB`, `WSRM`, `WSRS` | `<type><D>-<T>` | `WSRM14-2.5` |
| `FWSRC`, `FWSRB`, `FWSRM`, `FWSRA`, `FWSRS` | `<type>-D<D>-V<V>-E<E>-T<T>` | `FWSRS-D17.5-V6.5-E3-T7.5` |

D is the outside diameter, V the hole, E the depth of the countersink, T the thickness. The first group takes V and E from D. `-TKC` gives the second group
T +-0.01 mm.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker.

## What is modeled

A washer that lies on z = 0 around the Z axis, with the countersink in its upper face.

- **Printed and checked:** D, V, E, T and the 90 degrees, at their nominal values, and the face the countersink opens on.
- **E = T:** the page offers it, the first T of every fixed D for example. The hole then has no straight part and ends in a sharp edge.
- **Left out:** the two chamfers of the outside edges. The page prints a range for them, C0.2 to 0.5.
- **Not checked:** tolerances, surface roughness, material and surface treatment.

Not built in SolidCraft yet: there are no check records and no preview.
