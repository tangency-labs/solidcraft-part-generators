# MISUMI height adjusting spacers for flanged linear bushings

`misumi.lcsr.flange-spacer` 0.1.0: the plates that go under the flange of a linear bushing to set its height, in three flange shapes. Source:
MISUMI FA catalog 2019 US, p.384. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><nominal>-<T>`, for example `LCSR12-5`: round flange, for the bushing of a 12 mm shaft, 5 mm thick.

| Type | Flange | Nominal | T |
| --- | --- | --- | --- |
| `LCSR` | round | 6, 8, 10, 12, 13, 16, 20, 25, 30 | 1, 3, 5 |
| `LCSS` | square | the same | the same |
| `LCSC` | compact, two flats | the same | the same |

That is 81 codes. A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker; a code
without its thickness is answered with the three codes there are. The page says that the spacers do not fit the miniature flanged and the
compact flanged bushings.

## What is modeled

A flat plate across the X axis from x = 0 to x = T, with a sharp bore D on the axis and through holes d.

- **Round:** outside diameter H, four holes on P.C.D., on the Y and Z axes.
- **Square:** flats W apart across Y and Z, four holes on P.C.D. toward the corners.
- **Compact:** diameter H cut by two flats D + 5.9 apart across Y. Nominal 6 to 13: two holes A apart along Z. Nominal 16 to 30: four holes, F
  apart along Y and A apart along Z.
- **Drawn at nominal size:** T (+-0.1) and D (+0.2/0, from nominal 20 on +0.3/0).
- **Approximate:** the corners of the square flange. Their overall size H is printed, their form is not.
- **Not checked:** parallelism, material, surface.

## Other generators

The flanged bushings are in `misumi.lb.linear-bushing` and `misumi.lhrk.flanged-bushing`.
