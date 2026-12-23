# MISUMI stepped spacers and simultaneous grinding spacers

`misumi.dclb.stepped-spacer` 0.1.0. Stepped spacers DCLB, DCLM, DCLS, MCLB, MCLM and MCLS (MISUMI FA catalog 2019 US, p.2323)
and simultaneous grinding spacers DWSSB, DWSSM, DWSSS, DWSSKB and DWSSKM (p.2322). Every data row in `data/` cites the page.
Not made, endorsed or checked by MISUMI.

## Codes

As the part number examples print them:

- `<type>-D<D>-V<V>-H<H>-T<T>-L<L>`, for example `DCLS-D25.5-V12.5-H33.5-T10.7-L40.2`: spigot diameter 25.5, bore 12.5,
  flange diameter 33.5, flange length 10.7, spigot length 40.2 mm (50.9 mm overall).
- `<type>-D<D>-V<V>-L<L>`, for example `DWSSS-D35.5-V12.5-L58.4`.

| Types | L tolerance | Material |
| --- | --- | --- |
| `DCLB`, `DCLM`, `DCLS` | 0/-0.1 | 1045 carbon steel (black oxide, electroless nickel), 304 stainless steel |
| `MCLB`, `MCLM`, `MCLS` | +0.1/0 | the same |
| `DWSSB`, `DWSSM`, `DWSSS` | +-0.05 | the same |
| `DWSSKB`, `DWSSKM` | +-0.05 | O1 tool steel, 55 HRC min (black oxide, electroless nickel); D up to 30 |

Stepped spacers: D 5 to 50 in 0.5 steps; V, H inside the ranges and conditions of the D row; T 1 to 20 and L 1 to 50 in 0.1 steps;
L + T at most V x 8. Grinding spacers: D 4 to 50 in 0.5 steps; V 0 (solid), 2, 2.6 or 3 upward in 0.5 steps; L 1 to 50 or 100 in
0.1 steps; D - V at least 2, 4 or 6 depending on L; L at most V x 8; DWSSS from L 2. A refused code says why, in the same words
from SolidCraft and from the checker.

The page lists V 0 and also prints L <= V x 8, which would leave no length for a spacer without a bore. The condition is read as
a condition on the bore and is not applied to V 0.

## What is modeled

A spacer along the X axis, the first end face at x = 0. A stepped spacer has its flange (H, length T) first and the spigot
(D, length L) after it. With V 8 or more and L + T over V x 4 the bore has the central relief of p.2323: a wider middle part
between two H7 lengths of V x 2, one from each end face. Its diameter is drawn at V + 0.3, the middle of the printed +0.1 to +0.5.
The bore of a grinding spacer is drawn at V + 0.2, the middle of its printed +0.1 to +0.3.

Not modeled: edge chamfers (printed as "C0.5 or less", and C0.1 to 0.2 on grinding spacers up to D 16), surface roughness,
fit classes and tolerances, material and surface treatment.
