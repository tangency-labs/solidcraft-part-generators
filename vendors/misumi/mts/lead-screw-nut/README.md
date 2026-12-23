# MISUMI brass lead screw nuts

`misumi.mts.lead-screw-nut` 0.1.0: flanged nuts for 30 degree lead screws. Source: MISUMI FA catalog 2019 US, pp.836 and 837 (drawings,
sizes, materials, part number examples). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><d>`, for example `MTSPFR20`. d is the screw size in millimeters; the pitch comes with it.

| Type | Nut | Thread | Material | d | Codes |
| --- | --- | --- | --- | --- | --- |
| `MTSPFR` | compact, round flange, 4 holes | right-hand | brass | 10, 12, 14, 16, 20, 22, 25, 28, 32 | 9 |
| `MTSPFL` | compact, round flange, 4 holes | left-hand | brass | 14 to 32 as above | 7 |
| `MTSPNR` | compact, two flats and 2 holes | right-hand | brass | 14 to 32 as above | 7 |
| `MTSQR` | 3 slots | right-hand | C6782 | 14, 16, 20, 22, 25, 28, 32 | 7 |
| `MTRFR` | round flange, 4 holes | right-hand | brass | 10, 12, 14, 16, 20, 25, 28, 32 | 8 |
| `MTXFR` | round flange, 4 holes, fine pitch | right-hand | brass | 16, 20 | 2 |

`codes.txt` builds every code. d 10 and 12 are marked as MTSPFR only; asked for as MTSPFL or MTSPNR, the refusal names MTSPFR. The page's
"Available Types" table contradicts the dimension tables: it dashes d 10 to 32 for the compact types and marks d 8, 18, 36, 40 and 50,
which no table sizes. Only sizes with a row of dimensions are offered.

Refused, with the reason:

- `MTSER`: the drawing puts the flange between two ends of the pilot and labels the distance S, but no table or note gives S a value.
- `MTBLR`: the anti-backlash nut; the joint between its two nuts and the set screws have no printed positions.
- `MTSFR`: replaced by `MTRFR` on the page. `MTSPNL`, `MTSQL`, `MTRFL`, `MTXFL`: not listed, these come right-hand only.

## What is modeled

A nut along the X axis: the flange end face at x = 0, the pilot boss toward +X.

- **Printed and checked:** D (pilot), L1, D1, T, K, P.C.D., the hole or slot angles, the C0.5 chamfers and the R0.4 at the boss. On
  `MTSPNR` the two flats are D apart and the holes lie between them; on `MTSQR` each slot ends 35 degrees each side of its middle.
- **Appearance, approximate:** the threaded hole is a plain bore at d minus the pitch, the diameter the front view draws. The pitch and
  the hand are stated in the part description. A right-hand and a left-hand nut of one size have the same solid.
- **Left out:** the identification mark of `MTRFR`, which is drawn without a size.
- **Not checked:** the fit h8 (the nominal D is drawn), the printed mass (no density is printed) and the material.
