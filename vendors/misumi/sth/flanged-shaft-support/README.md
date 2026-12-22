# MISUMI US flanged shaft supports

`misumi.sth.flanged-shaft-support` 0.1.2 models round and square flanges,
with standard, long and thick sleeves. Sources: MISUMI FA 2019 US,
pp.294–297. Status: independent AI re-read of the rows, not reviewed by a person. Not made, endorsed or checked by MISUMI.

**Mounting dimensions match MISUMI's table; the outer outline is approximate.** Do not use the outline to check clearance:
MISUMI prints one shared drawing for all sizes, and our front outline is 2.2 mm
(`SSTHRNL16`) and 3.0 mm (`STHSL30`) away from it.

## Coverage

Four recipes cover the ordering types listed in `generator.toml`. Examples:
`STHRB12`, `STHSB12`, `STHRBN15`, `STHSBN15`. Availability follows each
printed type/size table, including long-sleeve restrictions, aluminum finish
restrictions and the starred tapped-mounting sizes. The optional `-MB` suffix
records supplied screws; it does not add screw geometry.

Codes are read as the catalog prints them: the size follows the type with
nothing between them (`STHR10`, `STHR10-MB` on p.294; `STHRBN10`,
`STHRBN10-MB` on p.296). `STHR-20`, which 0.1.0 inserted as `STHR20`, is
refused with the right code: `STHR-20: did you mean STHR20?`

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
GAPs; side overlays are absent. `checks/` holds the spec check of every code in
`codes.txt` for each tested SolidCraft version.

## Out of scope

Compact, end mounting, slit/clamp and other unmodeled ordering types are
refused. Economy E-/C- codes and non-US codes are refused without substitution;
the refusal names the US standard code when it is known. The code readers
and the checker give the same reason in the same words. Each design draws only
its own types; `sth-round` also reads the economy codes and the printed types
that are not modeled, only to refuse them with their reason.
Other alterations and unavailable type/size combinations are refused.

### Thick-sleeve mounting diameters

On the 2019 US catalog p.296, the round and square front views call out
`4-d1`; the radial sleeve taps are `2-M`. The dimension `F` belongs to the
compact flange, alongside `W`, rather than a round or square counterbore.
The standard family's tapped mounting option is separately labeled `M1`
on p.294; its type suffix `T` does not apply to the thick families. The
ordering and MB screw notes on pp.295 and 297 do not supply missing d1 values.

The thick table prints a blank merged d1 cell spanning sizes 10, 12, and 13
(S296 p.296; `data/conflicts.csv`, d1-gap). Codes requiring that diameter,
including MB alterations, are refused. No diameter is estimated or borrowed.
The round, square, and compact drawings share this table; compact types
remain outside the modeled scope. The table-check map checks every printed
d1 group and declares the blank group unchecked because exact blank
comparisons are unsupported. Printed diameters at size 8 and sizes 15–50
remain checked. Catalog rendering is unavailable locally; drawn rules and
positioned text confirm the merged cell boundaries.
