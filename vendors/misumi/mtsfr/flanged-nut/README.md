# MISUMI flanged lead screw nuts: flatted and square flanges

`misumi.mtsfr.flanged-nut` 0.1.0: nuts for lead screws with a flange that is cut to two flats or to a square. Source: MISUMI FA catalog
2019 US, p.834 (drawings, material, masses) and p.835 (dimension tables). Every data row in `data/` cites its page. Not made, endorsed or
checked by MISUMI.

## Codes

`<type><d>`, for example `MTSGR16`. d is the screw size in millimeters; the pitch comes with it.

| Type | Flange | Thread | d |
| --- | --- | --- | --- |
| `MTSNR` | two flats, 2 holes | right-hand | 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32, 36, 40, 50 |
| `MTSNL` | two flats, 2 holes | left-hand | the same without 8 |
| `MTSGR`, `MTSGL` | two flats, 4 holes | right-hand, left-hand | 10, 12, 14, 16, 18, 20, 22, 25, 28, 32, 36, 40, 50 |
| `MTSCR` | square, 4 holes | right-hand | 14, 16, 20, 22, 25, 28, 32 |

`codes.txt` builds every code. All of them are the sizes the page calls Standard.

Refused, with the reason:

- `MTSFR` and `MTSFL`, the round flange: their table prints no pilot diameter D, and the pilot is a fit. The other tables of the page print a
  D for the same d, but a size that is missing for one type is not taken from another. For d 10, 12, 14, 16, 20, 25, 28 and 32 the refusal of
  `MTSFR` names `MTRFR`, its RoHS compliant version, whose D is printed on p.837.
- `MTSNL8`, `MTSFL8` and `MTSCL`: right-hand only. Any d the table of the type does not list.

The sizes in the columns Compact are ordered as `MTSPFR`, `MTSPFL` and `MTSPNR`; `misumi.mts.lead-screw-nut` makes those and `MTRFR`.

## What is modeled

A nut along the X axis: the free flange face at x = 0, the pilot boss toward +X, the top of the page's front view at +Z.

- **Printed and checked:** D (pilot), L1, D1, T, K, P.C.D., the hole angles, W or W1, the C0.5 chamfers and the R0.4 at the boss. The flats
  face left and right (Y): D apart on `MTSNR` and `MTSNL`, W apart on `MTSGR` and `MTSGL`. The square of `MTSCR` stands on a corner, and D1 is
  its width across two corners.
- **Appearance, approximate:** the threaded hole is a plain bore at d minus the pitch. The pitch and the hand are stated in the part
  description; a right-hand and a left-hand nut of one size have the same solid. The corners of the square flange are arcs of the D1 circle;
  the page draws them rounder and prints no radius.
- **Not checked:** the fit h8 (the nominal D is drawn), the printed mass (no density is printed) and the material C6782.
