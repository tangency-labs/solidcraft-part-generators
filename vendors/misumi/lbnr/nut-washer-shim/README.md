# MISUMI hex nuts, flat washers and shim rings

Version 0.1.0: hex nuts (LBNR, SLBNR, KNTR, SKNTR), flat washers (PWF, SPWF) and shim rings (CIMRS, CIMRB, CIMR) from MISUMI's
2019 US catalog, as used in Voron printers. Every data row in `data/` cites its source in `sources.toml`. No MISUMI CAD or
images are included.

## Codes

| Type | Catalog page | Sizes | Codes | Example |
| --- | --- | --- | --- | --- |
| `LBNR` hex nut, JIS class 1, SWCH carbon steel, trivalent chromate | 2019 US p.2429 | M3 M4 M5 M6 M8 M10 M12 M16 | 8 | `LBNR5` |
| `SLBNR` hex nut, JIS class 1, 304 stainless steel | p.2429 | M2 M3 M4 M5 M6 M8 M10 M12 M16 | 9 | `SLBNR2` |
| `KNTR` hex nut, JIS class 3, SWCH carbon steel | p.2429 | M3 to M16, as LBNR | 8 | `KNTR3` |
| `SKNTR` hex nut, JIS class 3, 304 stainless steel | p.2429 | M3 to M16, as LBNR | 8 | `SKNTR5` |
| `PWF` flat washer, low carbon steel, JIS B 1256 | p.2434 | M2 M2.5 M2.6 M3 M4 M5 M6 M8 M10 M12 M16 M20 M24 | 13 | `PWF3` |
| `SPWF` flat washer, 304 stainless steel | p.2434 | as PWF | 13 | `SPWF5` |
| `CIMRS` shim ring, 304H stainless steel | p.2346 | d 2 to 45 mm | 990 | `CIMRS3-6-0.5` |
| `CIMRB` shim ring, C28000 brass | p.2346 | d 2 to 45 mm | 546 | `CIMRB4-8-0.1` |
| `CIMR` shim ring, low carbon steel equivalent | p.2346 | d 2 to 45 mm | 455 | `CIMR3-6-0.5` |

Nuts and washers: `<type><M>`, the type followed by the thread size in millimeters, as the catalog's part number example
`SLBNR10` writes it. Shim rings: `<type><d>-<D>-<T>`, the inner diameter, the outer diameter and the thickness in millimeters,
as the catalog's example `CIMRS5-12-0.1` writes it. The thickness is written as printed (`1.0`, not `1`). Only sizes, D and T the
catalog prints are accepted; any other value is refused with the list the catalog prints. `codes.txt` builds a sample of each
type; `tests/test_misumi_nut_washer_shim.py` reads every offered code.

## Voron parts covered

- M2 nut: `SLBNR2`. The availability dots of p.2429 also print M2 for `LBNR` and `KNTR`; those codes are not modeled yet (see "Left out").
- M3 hex nut: `LBNR3` (or `SLBNR3`, `KNTR3`, `SKNTR3`). M5 hex nut: `LBNR5`.
- M3 washer: `PWF3` (or `SPWF3`). M5 washer: `PWF5` (or `SPWF5`).
- 3x6x0.5 shim washer: `CIMRS3-6-0.5`. M5 1 mm shim: `CIMRS5-10-1.0`; the Voron list gives only the 5 mm bore and 1 mm
  thickness, so the outer diameter is a choice: every D the catalog prints for d 5 (7 to 10, 12 to 16 mm) is accepted.

Not covered: the M3 locknut (nylon insert lock nut) and the M4 knurled nut (DIN 466-B). The 2019 US catalog pages read for this
generator print no nylon insert nut table, and their knurled nut FRNT4 (D 16, T 4 mm) does not name DIN 466, so it is not
offered as one; a DIN 466 nut needs a maker's catalog table.

## What is modeled

- Nuts: a straight hexagonal prism along Z from z = 0, two corners on the X axis, sized by the printed width across flats B and the
  printed height: T for JIS class 1 (`LBNR`, `SLBNR`) and T1 for JIS class 3 (`KNTR`, `SKNTR`), as the two drawings label them. The
  thread is a plain bore at the major diameter M.
- Washers and shim rings: a flat ring of the printed d, D and thickness, centered on the Z axis, lower face at z = 0.
- Printed and checked: nuts B, height and M; washers d, D and t; shim rings d, D and T. The printed (e) across corners is shown in
  the check as a declared gap. The thread helix, pitch, chamfers, edge rounds and the shim ring tolerances are appearance or not
  modeled and never checked (`data/appearance.csv`). Material and surface are in the part properties as printed.

## Left out

Hex nuts M2.5, M2.6, M20 and M24 and the carbon steel M2 (p.2429 prints availability dots for most of them, but its size notes print narrower ranges),
left-hand (`LBNL`, `KNTL`, `SLBNL`), fine (`ANN`, `SANN`) and thin (`TNTR`, `STNTR`) nuts, the cost-saving boxes, washers for slotted
holes, spring and lock washers, shim ring packages and the configurable shim rings. The 2019 US catalog is the newest edition
MISUMI serves as a text PDF; its current product pages are script-rendered without table text.

- **0.1.1, changed:** `LBNR2.5` and the other M2.5 and M2.6 nut codes are refused with the list of modeled sizes, and the notes on p.2429
  give its availability dots as printed. No accepted code changed.
- **0.1.2, changed:** a code that lacks one hyphen is refused with the code it stands for (`CIMRS36-0.5: did you mean CIMRS3-6-0.5?`), in the same
  words from SolidCraft and the checker. No accepted code changed.

- **0.1.3, changed:** the SPWF washers no longer state JIS B 1256, which the page prints for PWF only; the list of nut sizes left out gives
  the right reason for each. No shape or accepted code changed.
- **0.1.4, changed:** the three catalog pages are cited in their newest editions. They print the same sizes for every part offered here. No shape or
  accepted code changed.

Not made, endorsed or checked by MISUMI.
