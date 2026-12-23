# MISUMI bearing spacers for the outer ring

`misumi.clbs.bearing-spacer` 0.1.0: the plain sleeves that keep the outer rings of two ball bearings apart in a housing (CLBS and CLBT,
each in four materials). Source: MISUMI FA catalog 2019 US, p.1064 (types, drawing, tolerances) and p.1065 (sizes, part number example,
alterations). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<L>`, for example `CLBS19-25.4`: outer diameter 19, length 25.4 mm. The bore d follows from D. Where the catalog lists one D with
two bores, the second has the letter A: `CLBS19` has d 14, `CLBS19A` has d 16. L is any length in 0.1 mm steps inside the range printed for
the size. `-LKC` or `-UKC` at the end orders the tighter length tolerance: `CLBS19-25.4-LKC`.

| Types | L tolerance | Material | Sizes | Lengths |
| --- | --- | --- | --- | --- |
| `CLBS`, `CLBT` | 0/-0.1, +0.1/0 | 5000 series aluminum alloy | 33 | 26,723 each |
| `CLBSB`, `CLBTB` | 0/-0.1, +0.1/0 | 1018 carbon steel or equivalent, black oxide | 33 | 26,723 each |
| `CLBSM`, `CLBTM` | 0/-0.1, +0.1/0 | 1018 carbon steel or equivalent, electroless nickel plating | 33 | 26,723 each |
| `CLBSS`, `CLBTS` | 0/-0.1, +0.1/0 | 304 stainless steel | 32 | 25,002 each |

That is 210,342 codes, and as many again with the alteration: LKC (L 0/-0.02) for the CLBS types, UKC (L +0.02/0) for the CLBT types. L runs
from 1 mm for D 6 to 16 and from 3 mm for the others, to 50 mm for D 6 to 19 and to 100 mm from 19A on. `codes.txt` builds every size once and
every type at both chamfers.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker: a D that is not listed
(with the printed list), a length outside the range or not in 0.1 mm steps, a size not offered in the material (D 70 in stainless steel), or an
alteration of the other tolerance side (with the right one). A code that lacks a hyphen is answered with the code it stands for. The page
leaves two availability cells empty (stainless steel, D 42A, L above 25 mm); those lengths are refused.

## What is modeled

A sleeve along the X axis, the first end face at x = 0.

- **Printed and checked:** L, the bore d and the outer diameter D, each against its printed limits; the chamfer on the bore edge at both ends, C0.5,
  or C0.2 or less for L less than 3 mm, each leg on its own; the outer edges are sharp, as drawn.
- **Drawn at the middle of the limits:** the printed limits d +0.1 to +0.3 and D -0.1 to -0.2 leave out the nominal value, so the bore is d + 0.2 and
  the outer diameter is D - 0.15 mm. L is drawn at its nominal value.
- **Approximate:** the chamfer for L less than 3 mm, drawn at the largest printed value, 0.2 mm. The catalog prints this note once under the
  inner and the outer ring drawings; it is read as valid for both.
- **Not checked:** (Dh), a reference dimension on the drawing; surface roughness, material and surface treatment.

The catalog lists the bearings each size fits; they are not stored on the part.

## Left out

- D 37 (bearing 6904ZZ): the page prints d 34 with Dh 32. Dh is the wide end of the bore chamfer, so it cannot be smaller than d. The size is
  refused until the catalog says which number is right.
- The spacers for the inner ring (`CLBU`, `CLBP` and their B, M and S types) are made by `misumi.clbu.bearing-spacer`.
