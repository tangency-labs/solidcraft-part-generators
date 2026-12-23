# MISUMI locating pins, spherical small head, tapped shank

`misumi.jpqs.locating-pin` 0.1.0, from the MISUMI FA catalog 2019 US, pp.1580 and 1581. Every data row in `data/` cites it. Not made, endorsed or checked
by MISUMI.

## Codes

| Form | Types | Sizes |
| --- | --- | --- |
| `JPQSTB6-4` | JPQS, SJPQS | P selected from the table; L and B fixed by D |
| `JPQSTA6-4.00`, `JPQSTD6-4.00` | JPQS, GJPQS, SJPQS, CJPQS | P in 0.01 steps; L and B fixed by D |
| `FPQSTA6-P4.00-L10-B5.5` | FPQS, GFPQS, SFPQS, CFPQS | P, L and B in the printed ranges; also written `FPQSTA6-4.00-10-B5.5` |

TA and TB are round heads, TD the diamond head. A D ending in T has the smaller thread. `-RC` (R0.5 instead of the relief) and `-LAC`
(wrench hole) go on the configurable forms only, never together.

## What is modeled

The pin lies on the X axis, tapped end at x = 0. L ends at the shoulder; B runs from the shoulder to where the sphere of radius P/2
starts, so the pin is L + B + P/2 long. Diamond lands face +Z and -Z.

- **Printed and checked:** D, P, L, B, W, C0.5, the relief, R0.5, the wrench hole, the thread and its depth.
- **Appearance:** the tap drill diameter. Not drawn: drill point, relief corner radii, center hole, identification groove.
