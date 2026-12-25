# MISUMI metal collars with configurable tolerances

`misumi.snc.metal-collar` 0.1.0: plain round spacer sleeves with the sizes and the tolerances to order. Source: MISUMI FA catalog 2019 US, pp.2328-2329.
Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type>-<tolerances>-V<V>-D<D>-L<L>`, for example `SNCS-GH-V10-D25-L50.5`: bore 10, outside 25, 50.5 mm long, g6 outside and H7 in the bore.

| Standard grade | Precision grade | Material | Surface |
| --- | --- | --- | --- |
| `SNCC` | `SNMC` | 1045 carbon steel | none printed |
| `SNCB` | `SNMB` | 1045 carbon steel | black oxide |
| `SNCM` | `SNMM` | 1045 carbon steel | electroless nickel |
| `SNCS` | `SNMS` | 304 stainless steel | none printed |

The first tolerance letter is for D (`G`, `H`, `N` or `X`), the second for V (`H`, `N` or `X`). `-LCB` to `-LCE` (standard grade) and `-LSB` to
`-LSE` (precision grade) choose another tolerance of L. None of them changes the model, except that H for V gives a long bore its relief.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker.

## What is modeled

A round part that stands on z = 0 along the Z axis, with the bore V through it.

- **Printed and checked:** V, D and L at their nominal values.
- **Our reading:** the least D of 9 and the thicker walls hold as soon as D has `G` or `H`, or V has `H`.
- **Left out:** the small edge chamfers, C0.5 or less.
- **Drawn at the middle of its limits:** the middle relief that the page adds to a long bore (V from 8, L over V x 4) with the tolerance `H` for V. It is printed as V +0.1 to +0.5 between two ends of V x 2; the part has V + 0.3, and a note says so.
- **Not checked:** tolerances, surface roughness, material and surface treatment.

Not built in SolidCraft yet: there are no check records and no preview.
