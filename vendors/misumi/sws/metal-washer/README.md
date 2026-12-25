# MISUMI metal washers with configurable tolerances

`misumi.sws.metal-washer` 0.1.0: plain round spacer washers with the sizes and the tolerances to order. Source: MISUMI FA catalog 2019 US, pp.2312-2313.
Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type>-<tolerances>-D<D>-V<V>-T<T>`, for example `SWSC-GH-D10-V4-T1`: outside 10, bore 4, 1 mm thick, g6 outside and H7 in the bore.

| Standard grade | Precision grade | Material | Surface |
| --- | --- | --- | --- |
| `SWSC` | `SWMC` | 1045 carbon steel | none printed |
| `SWSB` | `SWMB` | 1045 carbon steel | black oxide |
| `SWSM` | `SWMM` | 1045 carbon steel | electroless nickel |
| `SWSS` | `SWMS` | 304 stainless steel | none printed |

The first tolerance letter is for D (`G`, `H`, `N` or `X`), the second for V (`H`, `N` or `X`). `-TCB` to `-TCE` (standard grade) and `-TSB` to
`-TSE` (precision grade) choose another tolerance of T. None of them changes the model.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker.

## What is modeled

A round part that stands on z = 0 along the Z axis, with the bore V through it.

- **Printed and checked:** V, D and T at their nominal values.
- **Our reading:** the least D of 9 and the thicker walls hold as soon as D has `G` or `H`, or V has `H`.
- **Left out:** the small edge chamfers, C0.5 or less.
- **Not checked:** tolerances, surface roughness, material and surface treatment.

Not built in SolidCraft yet: there are no check records and no preview.
