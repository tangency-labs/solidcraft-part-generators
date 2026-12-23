# MISUMI sleeved set screw couplings

`misumi.cpf.set-screw-coupling` 0.1.0: two set screw casings with a serrated polyurethane sleeve between them (CPF, D 16, 20, 25 and 32).
Source: MISUMI FA catalog 2019 US, p.1120. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`CPF<D>-<d1>-<d2>`, for example `CPF20-10-10`: D 20, both bores 10 mm. d1 is at most d2. `LDC` in place of d1 and `RDC` in place of d2
order a bore in 0.1 mm steps: `CPF25-LDC7.6-RDC9.1`.

| D | Listed bores | LDC, RDC |
| --- | --- | --- |
| 16 | 3, 4, 5, 6, 6.35, 8 | 3 to 8 |
| 20 | 5, 6, 6.35, 8, 10 | 5 to 10 |
| 25 | 6, 6.35, 8, 10, 12 | 6 to 12 |
| 32 | 8, 10, 12, 14 | 8 to 14 |

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker: a D or bore that is
not listed (with the printed list and, inside the range, the `LDC` or `RDC` spelling), d1 larger than d2 (with the swapped code), `LDC` or
`RDC` in the wrong place, and a missing hyphen (with the code it stands for).

## What is modeled

Three bodies along the X axis: the d1 casing from x = 0, the d2 casing ending at x = L, and the sleeve. +Z is up and -Y is toward the
viewer of the catalog's side view.

- **Printed and checked** (the D 32 sleeve bores by size, not by end or length): L, the casing length B and the gap t between the casings, the outer diameter D, the bores d1 and d2 and their
  length l, the set screw holes M at F from each outer end, the sleeve length C, its diameter K over the teeth and its bore H.
- **Set screws:** one up and one toward the viewer in each casing, 90 degrees apart. A casing with a bore of 4 mm or less has one location only (the upper one is chosen).
  The page says "when d1 and d2 are 4 mm or less"; for a mixed pair this is read per casing.
- **Approximate:** the eight sleeve teeth and the matching casing pockets, and, on D 32, where the bore changes from 14 to 12 (10.1 mm from
  the d1 end, scaled from the drawing). The page does not say which way round the sleeve sits.
- **Left out:** edge chamfers, thread helix and pitch, the screws themselves.

## Left out

The jaw and spider couplings `CPJLW` (p.1121) are refused as not modeled: the page prints no dimensions for their jaws or spider.
