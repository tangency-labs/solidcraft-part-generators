# MISUMI B, BR, FL and MFL small deep groove ball bearings

Version 0.1.1: double shielded small deep groove ball bearings, plain and flanged, from MISUMI's 2019 US catalog, as used in
Voron printers. Every data row in `data/` cites its source in `sources.toml`. No MISUMI CAD or images are included.

## Codes

`<type><series>ZZ`: the type, the series digits exactly as MISUMI prints them (a trailing `A` where it prints one) and `ZZ`.

| Type | Catalog page | Series | Codes | Example |
| --- | --- | --- | --- | --- |
| `B` double shielded, 52100 bearing steel | 2019 US p.1028 | 682 to 638 (d 2 to 8 mm) | 35 | `B625ZZ` |
| `BR` double shielded, non-standard size | p.1028 | 52 to 148 (d 2 to 8 mm) | 11 | `BR148ZZ` |
| `FL` double shielded with flange | p.1032 | 682 to 6905 (d 2 to 25 mm) | 45 | `FL695ZZ` |
| `MFL` double shielded with flange, non-standard size | p.1032 | 104, 105, 126 and 148 (d 4 to 8 mm) | 4 | `MFL104ZZ` |

Only series the catalog prints are accepted; any other is refused with the list the catalog prints for that type.
`codes.txt` builds a sample of each type (its smallest, a middle and its largest part, and every part a Voron printer uses);
`tests/test_misumi_brg.py` reads every row.

## Voron bearings covered

MISUMI's part numbers differ from the Voron bills of materials' names; the match is by the bore, the outside diameter and the width:

- 625 bearing (5 x 16 x 5): `B625ZZ`.
- F695 flanged bearing (5 x 13 x 4, flange 15 x 1): `FL695ZZ`.
- MR85 bearing (5 x 8 x 2.5): `B675ZZ`, which is MISUMI's name for the 675 size.
- F623-RS flanged bearing (3 x 10 x 4, flange 11.5 x 1): `FL623ZZ`. MISUMI prints this size with metal shields (`ZZ`) only,
  not rubber seals (`RS`): the dimensions are the same, the closure is not. Order the sealed version from another source.

## What is modeled

- One solid ring along X with one face at x = 0 and the other at x = B. The bore is d, the outside is D. The flanged
  types have a plain flange disk of diameter D1 and thickness C at the x = B face; B counts the flange, as the catalog's drawing does.
- Printed and checked: d, D, B and, for FL and MFL, D1 and C.
- Appearance, approximate (never checked): a shallow recess on each face that suggests the shield sheet. The balls, the cage and
  the split between inner and outer ring are not modeled. See `data/appearance.csv`.
- Not modeled: the corner radius r (min), load ratings, speeds, the installation dimensions Ds, dh and R, and the mass.
- FL and MFL: the small relief groove in the outer surface beside the flange,
  drawn on p.1032 without a size, is not modeled.

## Left out

The stainless SB, SBR, SFL and SMFL types (the next pages of the catalog print the same dimensions for stainless steel), the
single shielded, rubber sealed (non-contact and contact), economy and open types, the retaining ring types and the larger
bearings. The flanged table prints no series 602, 628, 633, 634, 635, 636 or 638, so those FL codes are refused. The 2019 US catalog is the newest
edition MISUMI serves as a text PDF; its current product pages are script-rendered without table text.

Not made, endorsed or checked by MISUMI.
