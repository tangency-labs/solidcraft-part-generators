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
| `FNCA` | `FNCAA` | 2017 aluminum alloy | none printed |
| `FNCLA` | `FAASC` | 2017 aluminum alloy | clear anodize |
| `FNCLAB` | none | 2017 aluminum alloy | black anodize |
| `FNCLSS` | `FSASC` | 304 stainless steel | none printed |
| `FNCLSSR` | `FSASCR` | 304 stainless steel | low temperature black chrome |

One alteration may follow:

- `-CC<size>` chamfers the outside at one end, `-WCC<size>` at both ends.
- `-CV<size>` chamfers the bore at one end, `-WCV<size>` at both ends, for D up to 20.
- `-AC<length>-Q<angle>` tapers one end, `-WAC<length>-Q<angle>` both ends, with Q 15, 20, 30 or 60 degrees.
- `-VKC`, `-DKC`, `-HKC`, `-VKC-DKC` and `-VKC-HKC` change tolerances, not the model; only on a long bore does `VKC` add the relief below.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker.

## What is modeled

A sleeve that stands on z = 0 along the Z axis. A chamfer or taper at one end is at the upper end.

- **Printed and checked:** V, D, L, the chamfers and the tapers, at their nominal values.
- **Read against the print:** the page writes L - CC <= 5. It is read as 5 mm or more, like the rules L - CV >= 5 and AC <= L - 5 beside it.
- **Refused although printed:** `VM`, `VMA`, `MC`, `WMC`, `SLC`, and `CVE` (another bore), because the page contradicts itself on its steps and does not say which V goes with it.
- **Drawn at the middle of its limits:** the relief that `VKC` adds to a long bore (V from 8, L from V x 5) between two ends of V x 2. The page prints V +0.1 to +0.5; the part has V + 0.3, and a note says so.
- **Left out:** the small edge chamfers, C0.5 or less.
- **Not checked:** tolerances, surface roughness, concentricity, material and surface treatment.
