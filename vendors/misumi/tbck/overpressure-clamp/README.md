# MISUMI timing belt fittings, overpressure prevention type

`misumi.tbck.overpressure-clamp` 0.1.0: a toothed rack and a support plate that clamp the end of a timing belt. The two plates touch each other, so the
belt cannot be crushed. Source: MISUMI FA catalog 2019 US, p.1448. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

**The teeth are not modeled.** The page prints no tooth form, so the rack has a smooth strip whose top lies at the tooth tips. Use the model for outline,
holes and thickness, not for making a clamp that must grip a belt.

## Codes

`TBCK-<belt type><belt nominal width>`, for example `TBCK-XL025`. Belt types: XL, L, H, S3M, S5M, S8M, MA3, MA5, MA8, T5, T10, AT5 and AT10; the widths
differ per type and a refusal lists them. That is 38 codes, and `codes.txt` builds all of them.

Four codes are refused because the printed numbers do not fit together:

| Code | Why |
| --- | --- |
| `TBCK-MA5100` | P is printed as 7 mm, so the holes would lie in the belt channel |
| `TBCK-MA5250` | B is printed as 37 mm here and as 42 mm for the same rack on p.1449 |
| `TBCK-T10100` | printed with W 20 mm, the size of a belt width 200 |
| `TBCK-T10200` | not printed; see the line above |

## What is modeled

Two bodies, `Rack` and `SupportPlate`. The belt runs along X, the back of the rack is z = 0, and the support plate lies on the shoulders of the rack.

- **Printed and checked:** A, B, W, T1, h, T2, the channel W+1 wide and T3 deep, the hole pattern L and P, the threads M in the rack and the holes d in the
  support plate.
- **Approximate:** the tap drill diameters, which the page does not print.
- **Not modeled:** teeth, belt and the included screws.
- **Not checked:** the limits of h and T3 (0.04 mm to both sides), material and surface treatment.
