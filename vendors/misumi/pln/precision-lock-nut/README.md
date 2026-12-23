# MISUMI precision lock nuts

`misumi.pln.precision-lock-nut` 0.1.0: the slotted round nuts that clamp a bearing on a shaft and are locked by set
screws, `PLN` (high-grade) and `PLNY` (standard). Source: MISUMI FA catalog 2019 US, p.1062 (drawing, sizes, materials, part number example).
Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><M>`, for example `PLNY8`. M is the thread size in millimeters; the fine pitch follows from it and is not part of the code.

| Type | End face perpendicularity | M | Codes |
| --- | --- | --- | --- |
| `PLN` | 0.002 max | 8, 10, 12, 15, 17, 20, 25, 30, 35, 40, 45, 50, 55, 60 | 14 |
| `PLNY` | 0.005 max | the same | 14 |

Both types have the same shape, material (4140 alloy steel or equivalent, 28-32 HRC) and finish (black oxide). The page has no availability
dots: one type cell beside all 14 sizes names both types. `codes.txt` builds every code.

Any other M is refused with the printed list. `PLNM20`, `PLNY08`, `PLN-Y8` and `PLN8X0.75` are answered with the code they stand for. SolidCraft
and the checker give the same words.

## What is modeled

A nut along the X axis: the raised end face, the bearing side, at x = 0 and the far end face at x = B. The first set screw points to +Z.

- **Printed and checked:** B, D, M, the raised end face (d, 0.5 mm high, inside B, on the bearing side only), for each of the four slots its width S
  and its depth T from the line between the two corners of the slot (the floor
  is sqrt(D^2 - S^2)/2 - T from the axis), and the number and size m of the set-screw holes.
- **Measured from the drawing, not a printed dimension:** the set-screw holes sit in the middle of the outside wall; in the nuts with three, the
  others are 110 degrees from the first. The slots are at 45 degrees to the first set screw.
- **Appearance, approximate:** the thread is a plain bore at the nominal diameter M, and the set-screw threads are plain holes at m. In the nuts
  with two set screws (M8 to M17) the holes are drawn opposite each other, because the page does not draw such a nut.
- **Left out:** the set screws with their phosphor bronze tips (no length is printed) and the chamfer on the outer edge of the far end, which the
  page draws without a size.
- **Not checked:** perpendicularity, thread accuracy (ISO class 4H), material, hardness, surface treatment and the maximum tightening torque of the
  set screws; none of this is stored on the part. The page prints no tolerances for the sizes, and the nominal values are drawn.

In M12 and M15 the slot floors are 0.11 and 0.09 mm nearer to the axis than the edge of the raised face, so each slot cuts a small flat into it.
That is what the printed D, S, T and d give; the page's one drawing has other proportions and shows the raised face whole.
