# MISUMI H type timing pulleys (ATP, ATPA, ATPT families)

Version 0.1.0: 12.7 mm pitch H type timing pulleys from MISUMI's 2019 US catalog, p.1360 and p.1361. Every data row in `data/` cites its
source in `sources.toml`. No MISUMI CAD or images are included.

## Codes

`<type><teeth><width>-<shape>-<bore>`, for example `ATP18H150-B-H20`.

| Field | Values |
| --- | --- |
| type | `ATPA` `ATPB` `ATPK` `ATPN` (aluminum, 14 to 36 teeth), `ATPT` `ATP` `ATPP` (carbon steel, 14 to 72 teeth) |
| teeth | 14 15 16 17 18 19 20 21 22 24 25 26 28 30 32 34 36 38 40 42 44 48 50 60 72 |
| width | `H075` `H100` `H150` `H200`; above 36 teeth only `H100` and `H150` |
| shape | `A` flanged, no hub (14 to 50 teeth); `B` flanged with a hub (14 to 36); `D` no flanges, hub and recessed faces (38 to 48, 60, 72) |

| Bore | Meaning | Shapes |
| --- | --- | --- |
| `H<d>`, `HU<letter>` | round hole, millimeters or inch letter | A B D |
| `P<d>` | round hole with two tapped holes 120 degrees apart | A B D |
| `V<d>-Z<Z>-J<J>` | step of diameter Z, depth J, on the near end (opposite the hub) | A B |
| `F<d>-Z<Z>-J<J>` | the same step on the hub end | B |
| `Y<d>-Q<Q>-R<R>-S<S>-T<T>` | a step on each end: Q by S near, R by T far | A |
| `WB<d>-Q<Q>-R<R>-S<S>-T<T>` | two steps from the near end: Q to depth S, then R for T more | A |

The bore ranges are the page's, by teeth and shape. Z - d is at least 2 on `V` (printed); on `F` the page prints no such limit and Z only has to be larger than d.
The page prints no ordering example for `WB`; its form follows the column order of the part number header, as the `Y` example does.

## What is modeled

The pulley lies along X: the toothed body from x = 0 to W, the hub of the B and D shapes from W to L. Checked: W or L, the outside, hub,
flange and shoulder or recess diameters, the 2.5 mm from each end to the flange, the flange thickness, the recess depth H, the bore and
its steps with their depths and sides, the keyway width and depth of the `N` bore, and the position and angle of the tapped holes.

The `N` bore (p.1360: New JIS Keywayed Bore + Tap) takes b and t from the New JIS (B1301) table on the MISUMI European catalog p.1498,
because the US keyway page p.1338 is not served. The keyway lies under one of the two tapped holes, as p.1360 draws it.

Appearance, approximate (never checked): the teeth (a plain cylinder at the O.D.), the slant of the flange rim, the shoulder running out
to W, and the tap drill of the tapped holes.

## Left out

- The keyed bores `NU` and `C`: their keyway dimensions are on p.1338, not on this page.
- `N` bores above 50 mm: 51 to 54 cannot be manufactured (p.1360) and the New JIS keyway table ends at 50N.
- `H300`: printed in the dimension table but not in the part number table.
- The D shape at 50 teeth: the table prints E (175) under 50 teeth, the note gives the parenthesized values to 38-48 teeth.
- The tapped inch bore `PU`: the tapped hole table is headed P / N / C and prints no thread size for an inch bore.
- Tapped bores above 65 mm: the table prints no size.
- Every alteration, and the set screws themselves.

Not made, endorsed or checked by MISUMI.
