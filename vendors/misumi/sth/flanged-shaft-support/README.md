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

Set-screw taps, their thread diameters, axial stations and angular placement
remain declared GAPs. Material, finish, roughness, perpendicularity and MB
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
