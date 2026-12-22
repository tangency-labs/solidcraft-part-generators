# MISUMI lock nuts for bearings

`misumi.jln.lock-nut` 0.1.0: the slotted round nuts that hold a bearing on a shaft, `JLN` in steel and `JLNS` in stainless steel. Source:
MISUMI FA catalog 2019 US, p.1060 (drawing, sizes, materials, part number example). Every data row in `data/` cites it. Not made, endorsed or
checked by MISUMI.

## Codes

`<type><No.>`, for example `JLN25`. The No. is the thread size in millimeters.

| Type | Material | No. | Codes |
| --- | --- | --- | --- |
| `JLN` | 1018 carbon steel or equivalent | 10, 12, 15, 17, 20, 25, 30, 35, 40, 45, 50 | 11 |
| `JLNS` | 303 stainless steel to No. 20, 304 from No. 25 | the same | 11 |

The page has no availability dots. A size counts as offered in a material when its No. is listed and the type's own weight column prints a
value; all 22 cells do. `codes.txt` builds every code.

Any other No. is refused with the printed list. The sets of nut and tooth lock washer, `JLNK` and `JLNSK`, are refused as not modeled, and the
refusal names the nut alone (`JLNK10`: `JLN10`). SolidCraft and the checker give the same words.

## What is modeled

A nut along the X axis: the plain end face at x = 0, the chamfered end face at x = B, the four slots on the Y and Z axes.

- **Printed and checked:** D1, B, M, the outer chamfer (30 degrees from the end face, down to D2, on one end only), and for each slot its
  width S, its depth T from D1, and the distance d between the floors of opposite slots. The slots run through the whole thickness.
- **Appearance, approximate:** the thread is a plain bore at the nominal diameter M. The pitch and the class (JIS B 0211 6H, Class 2) are in the
  part properties.
- **Left out:** the small chamfer at both ends of the bore, which the page draws without a size.
- **Not checked:** the reference weight (no density is printed) and the material; both are in the part properties. The page prints no tolerances
  for D1, D2, B, d, S and T, and the nominal values are drawn.
