# MISUMI timing belt fittings, hole position configurable type

`misumi.tbcf.configurable-rack` 0.1.0: the toothed rack of a timing belt clamp, with the number, kind and place of the holes as ordered. It comes without a
support plate. Source: MISUMI FA catalog 2019 US, p.1449. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

**The teeth are not modeled.** The page prints no tooth form, so the rack has a smooth strip whose top lies at the tooth tips. Use the model for outline,
holes and thickness, not for making a rack that must grip a belt.

## Codes

`TBCF-<belt type><belt nominal width>-<holes>-<N or M><screw>-L<L>-P<P>`, for example `TBCF-S5M250-4H-M4-L48-P31.5`.

| Field | Values |
| --- | --- |
| belt type and width | 52 sizes in 15 belt types; a refusal lists the widths of a type |
| holes | 4H, 6H, 8H |
| N or M | N through holes, M tapped holes |
| screw | 3, 4, 5; the narrow MXL, S2M and S3M sizes take only 3 or 3 and 4 |
| L | first to last hole in whole millimeters, in the printed range; with 8H a multiple of 3 |
| P | row to row in steps of 0.5 mm, in the printed range |

The machining limits on the page are applied too: A >= L + hole + 6, hole to hole >= hole + 3, B >= P + hole + 4 and P >= W + hole + 1, where the hole is
the thread size or the diameter d. Altogether 535,490 codes; `codes.txt` has the printed examples and one code of every size.

Refused: `TBCF-L150`, whose belt width W is printed as 3.1 mm, and the alterations AC and BC, which are not modeled.

## What is modeled

One body. The belt runs along X, the back is z = 0 and the toothed strip is on top.

- **Printed and checked:** A, B, W, T1, h, the places of the holes from L and P, and the through holes d or the threads M.
- **Approximate:** the tap drill diameters, which the page does not print.
- **Not modeled:** the teeth.
- **Not checked:** the limits of h (0.04 mm to both sides), material and surface treatment.
