# MISUMI spacers for linear bushings

`misumi.lbs.bushing-spacer` 0.1.0: the plain sleeves that keep two linear bushings apart in one housing, in steel and aluminum, with or without
an oil groove. Source: MISUMI FA catalog 2019 US, p.384. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><No.>-<L>`, for example `LBSA12-55`: aluminum, for bushings on a 12 mm shaft, 55 mm long. `-MC` at the end adds the oil groove.

| Type | Material | No. | L, 1 mm steps |
| --- | --- | --- | --- |
| `LBS` | 1045 carbon steel or equivalent, black oxide | 3, 4, 5, 6, 8 | 5 to 50 |
| | | 10, 12, 13, 16, 20, 25 | 10 to 100 |
| | | 30, 35, 40, 50 | 10 to 150 |
| `LBSA` | 5052 aluminum alloy | the same | the same |

That is 2,680 codes, and as many again with `-MC`. A code that is not in the catalog is refused with the reason, in the same words from
SolidCraft and from the checker. The page says that the spacers do not fit compact linear bushings.

## What is modeled

A sleeve along the X axis, the first end face at x = 0, with sharp edges as drawn.

- **Drawn at the middle of the limits:** L - 0.15 (printed -0.1/-0.2) and D - 0.2 (printed -0.1/-0.3).
- **Drawn at nominal size:** the bore d (printed +0.3/0).
- **MC:** a groove of width A and depth B around the outside, centered on the length, and two holes d1 from its middle to the bore, on the Z axis.
- **Not checked:** surface roughness, material and surface treatment.

## Other generators

The bushings are in `misumi.lb.linear-bushing`. The spacers `CLBS` for ball bearings are another part: `misumi.clbs.bearing-spacer`.
