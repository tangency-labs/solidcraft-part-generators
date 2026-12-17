# MISUMI US flanged shaft supports

`misumi.sth.flanged-shaft-support` 0.1.0 models round and square flanges,
with standard, long and thick sleeves. Sources: MISUMI FA 2019 US,
pp.294–297. Status: needs review. Not made, endorsed or checked by MISUMI.

## Coverage

Four recipes cover the ordering types listed in `generator.toml`. Examples:
`STHRB12`, `STHSB12`, `STHRBN12`, `STHSBN12`. Availability follows each
printed type/size table, including long-sleeve restrictions, aluminum finish
restrictions and the starred tapped-mounting sizes. The optional `-MB` suffix
records supplied screws; it does not add screw geometry.

`codes.txt` is a deterministic representative cover of every ordering type,
printed size per family, recipe row, material/finish, accessory and each
type's shortest and longest length. Python tests exercise all printed
ordering combinations independently of geometry.

## Checks and gaps

The checker reads cited catalog data independently of the packaged reader
tables. It checks the H7 bore interval, sleeve diameter and wall, flange
extents and thickness, length from the mounting face, mounting pitches and
hole diameters. Square flanges also check both widths K. Tapped mounting
holes use nominal cylinders; thread helices remain a GAP.

Set-screw taps are nominal M cylinders through the sleeve wall into the bore.
The checker measures every diameter, axial station, radial axis offset and signed
direction from inserted cylinder faces. The front views place the two taps on
the negative-Y diagonals, 90 degrees apart. Standard axes are at l; long size 12
axes are at l1. For larger long sleeves, the side-view dimension lines on
p.294 and p.296 repeat l1 between axes: the second station is 2*l1,
not L1-l1. Thread helices and unprinted entry chamfers are not guaranteed. Material, finish, roughness, perpendicularity and MB
screw requirements are metadata with GAP rows, not verified manufacturing
claims. No mass or density is assumed or checked. Chamfers and surface
finish thickness are not modeled.

Front proof hooks use the shared catalog schematics and independent H/P
calibration. Schematic distortion and hidden sleeve edges remain diagnostic
GAPs; side overlays are absent. Geometry verification, fresh check records,
preview and public proof artifacts must be produced on a SolidCraft worker.

## Out of scope

Compact, end mounting, slit/clamp and other unmodeled ordering types are
refused. Economy E-/C- codes and non-US codes are refused without substitution.
The Python checker retains detailed catalog reasons and any known US
standard equivalent. Each design advertises only the types it builds.
Other alterations and unavailable type/size combinations are refused.

### Thick-sleeve mounting diameters

On the 2019 US catalog p.296, the round and square front views call out
`4-d1`; the radial sleeve taps are `2-M`. The dimension `F` belongs to the
compact flange, alongside `W`, rather than a round or square counterbore.
The standard family's tapped mounting option is separately labeled `M1`
on p.294; its type suffix `T` does not apply to the thick families. The
ordering and MB screw notes on pp.295 and 297 do not supply missing d1 values.

The thick table leaves d1 blank at sizes 10, 12, and 13. Those data cells
remain empty. Their drawn mounting holes are labeled "(appearance, approximate)"
and use a design-only estimate of 0.12 times P, independently of size 8's
printed 3.5 mm. Neither the checker nor the proof dimension table checks
these estimated diameters. Count and center locations retain their checks.
The printed merged values 5.5, 6.6, and 9 for subsequent size groups remain
catalog dimensions. Visual confirmation of the PDF and a clean table-check
record are still required before release.
