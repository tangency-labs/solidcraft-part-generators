# MISUMI flanged metal collars

`misumi.tcl.flanged-collar` 0.1.0: turned collars with a flange at one end and a bore from end to end. Source: MISUMI FA catalog 2019 US, pp.2330-2331. Every
data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Types | Code | Example |
| --- | --- | --- |
| `TCLB`, `TCLM`, `TCLA`, `TCLSS` | `<type><V>-<D>-<L>` | `TCLB10-20-60` |
| `FTCLS`, `FTCLC`, `FTCLB`, `FTCLM`, `FTCLBB`, `FTCLA`, `FTCLAB`, `FTCLSS`, `FTCLCH`, `FTCLBH`, `FTCLMH`, `FTCLSK`, `FTCLSH` | `<type>-V<V>-D<D>-H<H>-T<T>-L<L>` | `FTCLB-V10.5-D20-H30-T4-L23.8` |
| `FTCLMC`, `FTCLMB`, `FTCLMM`, `FTCMSH` (precision grade) | the same | `FTCLMB-V10.5-D20-H30-T4-L23.8` |

V is the bore, D the outside diameter, H and T the diameter and the thickness of the flange, L the length over everything. The first group has a flange of
D + 4 by 5 mm.

One alteration may follow on the types that are neither anodized nor hardened: `-CC<size>` chamfers the end away from the flange. `-TCB` to `-TCE`, `-TSA` to `-TSE`
and `-VKC` change a tolerance, not the model. The printed `WCC`, `VM`, `VMA`, `MC`, `WMC` and `SLC` are refused, because they are not drawn.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker.

## What is modeled

A collar that stands on its flange at z = 0, along the Z axis.

- **Printed and checked:** V, D, H, T, L and CC at their nominal values, and the end the flange and the chamfer are on.
- **Left out:** the small chamfers of the outside edges. The page prints only an upper limit, C0.5 or less.
- **Read strictly:** `FTCLSK` and `FTCLBB` must keep both printed wall rules, the one by D and the one by L.
- **Not checked:** tolerances, hardness, surface roughness, material and surface treatment.

Not built in SolidCraft yet: there are no check records and no preview.
