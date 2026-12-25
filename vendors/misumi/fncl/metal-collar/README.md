# MISUMI metal collars with configurable dimensions

`misumi.fncl.metal-collar` 0.1.0: plain round spacer sleeves with the bore, the outside diameter and the length to order. Source: MISUMI FA catalog 2019 US,
pp.2326-2327. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type>-V<V>-D<D>-L<L>`, for example `FNCLB-V10.5-D19.5-L50.5`: bore 10.5, outside 19.5, 50.5 mm long.

| Standard grade | Precision grade | Material | Surface |
| --- | --- | --- | --- |
| `FNCL` | `FAC` | 1018 carbon steel | none printed |
| `FNCLC` | `FACS` | 1045 carbon steel | none printed |
| `FNCLB` | `FABSC` | 1045 carbon steel | black oxide |
| `FNCLM` | `FAMSC` | 1045 carbon steel | electroless nickel |
| `FNCLR` | `FARSC` | 1045 carbon steel | low temperature black chrome |
| `FNCLBB` | none | C36000 brass | none printed |
| `FNCLA` | `FAASC` | 2017 aluminum alloy | clear anodize |
| `FNCLAB` | none | 2017 aluminum alloy | black anodize |
| `FNCLSS` | `FSASC` | 304 stainless steel | none printed |
| `FNCLSSR` | `FSASCR` | 304 stainless steel | low temperature black chrome |

One alteration may follow:

- `-CC<size>` chamfers one end, `-WCC<size>` both ends.
- `-AC<length>-Q<angle>` tapers one end, `-WAC<length>-Q<angle>` both ends, with Q 15, 20, 30 or 60 degrees.
- `-VKC`, `-DKC`, `-HKC`, `-VKC-DKC` and `-VKC-HKC` change tolerances, not the model.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker.

## What is modeled

A sleeve that stands on z = 0 along the Z axis. A chamfer or taper at one end is at the upper end.

- **Printed and checked:** V, D, L, the chamfers and the tapers, at their nominal values.
- **Read against the print:** the page writes L - CC <= 5. It is read as 5 mm or more, like the rule AC <= L - 5 beside it.
- **Refused although printed:** `VM`, `VMA`, `MC`, `WMC`, `SLC`.
- **Left out:** the relief that `VKC` adds to the middle of a long bore (V from 8, L from V x 5), printed as V +0.1 to +0.5. A note on the part says so.
- **Left out:** the small edge chamfers, C0.5 or less.
- **Not checked:** tolerances, surface roughness, concentricity, material and surface treatment.

Not built in SolidCraft yet: there are no check records and no preview.
