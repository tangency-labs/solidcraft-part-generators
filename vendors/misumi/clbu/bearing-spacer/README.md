# MISUMI bearing spacers for the inner ring

`misumi.clbu.bearing-spacer` 0.1.0: the plain sleeves that keep the inner rings of two ball bearings apart on a shaft (CLBU and CLBP,
each in four materials). Source: MISUMI FA catalog 2019 US, p.1064 (drawing, tolerances, sizes) and p.1065 (part number example, alterations).
Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><d>-<D>-<L>`, for example `CLBU10-17-33.5`: bore 10, outer diameter 17, length 33.5 mm. L is any length in 0.1 mm steps inside
the range printed for the size. `-LKC` or `-UKC` at the end orders the tighter length tolerance: `CLBU10-17-26.3-LKC`.

| Types | L tolerance | Material | Sizes d-D | Lengths |
| --- | --- | --- | --- | --- |
| `CLBU`, `CLBP` | 0/-0.1, +0.1/0 | 5000 series aluminum alloy | 34 | 30,884 each |
| `CLBUB`, `CLBPB` | 0/-0.1, +0.1/0 | 1018 carbon steel or equivalent, black oxide | 49 | 44,539 each |
| `CLBUM`, `CLBPM` | 0/-0.1, +0.1/0 | 1018 carbon steel or equivalent, electroless nickel plating | 49 | 44,539 each |
| `CLBUS`, `CLBPS` | 0/-0.1, +0.1/0 | 304 stainless steel | 34 | 30,134 each |

That is 300,192 codes, and as many again with the alteration: LKC (L 0/-0.02) for the CLBU types, UKC (L +0.02/0) for the CLBP types. The
longest L is 50 mm for the seven sizes 3-5 to 8-11 and 10-12, and 100 mm for the others. `codes.txt` builds every size once and every type at both chamfers.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker: a d or D that is not
listed (with the printed list), a length outside the range or not in 0.1 mm steps, a size not offered in the material, or an alteration of the
other tolerance side. A code that lacks a hyphen is answered with the code it stands for. The page leaves two availability cells empty
(stainless steel, d 25, D 31, L above 25 mm); those lengths are refused.

## What is modeled

A sleeve along the X axis, the first end face at x = 0.

- **Printed and checked:** L, the bore d and the outer diameter D, each against its printed limits; the chamfer on both outer edges, C0.5, or C0.2 or
  less for L less than 3 mm, each leg on its own; the bore edges are sharp, as drawn.
- **Drawn at the middle of the limits:** the printed limits d +0.1 to +0.3 and D -0.1 to -0.3 leave out the nominal value, so the bore is d + 0.2 and
  the outer diameter is D - 0.2 mm. L is drawn at its nominal value.
- **Approximate:** the chamfer for L less than 3 mm, drawn at the largest printed value, 0.2 mm.
- **Not checked:** (Ds), a reference dimension on the drawing; surface roughness, material and surface treatment.

The catalog lists the bearings each size fits; the part properties repeat them. It notes that a spacer with L less than 3 mm cannot be used
with the bearings marked with an asterisk (674ZZ and 675ZZ).

## Left out

The spacers for the outer ring (`CLBS`, `CLBT` and their B, M and S types) are refused as not modeled: p.1065 prints them with the chamfer on
the bore, and its row for D 37 gives d 34 with Dh 32, which contradict each other.
