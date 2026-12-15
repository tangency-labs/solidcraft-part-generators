# MISUMI shaft holders

Draft recipe for US SHST standard, wide and dowel T-shaped slit supports, 2019 US p.307.
Selectable and 0.1 mm configurable heights use the printed table. Steel,
stainless steel and aluminum finishes share the same nominal geometry.
Economy E-/C- codes are refused, with their known US replacement.

The model is a named T-profile extrusion with shaft bore, slit and mounting
holes plus the clamp clearance hole, counterbore and nominal tapped-jaw
thread envelope. It is not Checked.
The thread helix, thread minor diameter and hardware are omitted.
SHA remains unmodeled and is refused.
See the root lane notes for outstanding scope and proof work.

The tapped jaw uses the printed M nominal diameter as a cylindrical thread
envelope, not as a tapping drill diameter. Blind depths are measured from the
slit wall; through-hole extent still has a declared GAP. The model does not
establish thread fit, pitch or minor diameter.

Per-size proof hooks locate the shared p.307 front-view schematic at the
extrusion start face x=0. Printed L and H1 calibrate both axes; proof notes
report the scale ratio and half-stroke uncertainty for the requested size and
height. These overlays are diagnostic and have not been executed in CI.

Wide SHST uses the separate p.307 table, including 5052 aluminum for SHSTAN.
D8–25 have two mounting holes and one clamp; D30–50 use a second recipe
with four mounting holes and two clamps at quarter-depth stations.

Dowel supports SHSTBK, SHSTMK and SHSTSK use a separate recipe for D8–50
(2019 US p.307). Parenthesized heights are unavailable with the dowel hole.
The underside locating hole uses the printed Q and blind depth l1; its H7
manufacturing tolerance is not modeled. The per-size front overlays remain
diagnostic metadata pending CI rendering.

Standard side slit SHWTB/M/S/A and their configurable H types use the
2019 US p.308 table. A separate recipe cuts the side slit and vertical clamp
holes, with independent dimension checks and per-size diagnostic overlays.
D8, 10, 12, 13, 16, 20, 25, 30, 35 and 40 are supported. D15 is not listed
for standard SHWT. Configurable heights use 0.1 mm increments within each
printed range; selectable types accept only printed heights.

Wide side-slit SHWTBN/MN/SN/AN D8–40 use the printed US p.308 table.
All selectable heights are sampled. D30–40 uses a separate recipe with two
clamps and four mounting holes at quarter-depth stations, spaced T/2 apart.
The checker measures both clamp stations and their blind depths independently.
SHA remains unfinished. No geometry proof is claimed.

The pending precision-cast wide SHA inventory in `data/cast_wide_sizes.csv`
records the six sizes on 2019 US p.303. Its `not_modelled` rows are source
transcriptions, not accepted ordering codes or geometry checks. `NONE` means
T1 is absent for D10–16. Mass columns are grams per piece, with separate
printed values for steel and aluminum. No density has been established for
these pending types. SHATN, SHAMN, SHASSN and SHAN remain explicitly refused.

The standard precision-cast inventory in `data/cast_standard_sizes.csv`
records all 25 ordering numbers on 2019 US p.303, including the eight alternate
center-height numbers. `key` preserves the printed No.; it must not be parsed
as a bore diameter. `types` records printed availability, including the No.6
steel dots and SHA-only No.18. B1, B2 and B3 locate the cast character area;
no lettering geometry is claimed. All rows remain `not_modelled`, and these
codes remain refused until their recipes and independent checks exist.

`data/cast_types.csv` records the nine standard/wide material and finish
combinations from the p.303 type tables. `cast_ordering_conflicts.csv` keeps
the unstarred No.6 steel availability contradiction and SHAD/SHAKD header
mismatch explicit. Neither has been resolved into accepted geometry or an
ordering alias. Every inventoried size/type combination has a refused sample
in `codes.txt`; CI must continue to reject them until models are implemented.

`data/cast_callouts.csv` separately inventories the p.303 drawing labels for
every standard and wide size: two front top R1 rounds, two side foot R1
rounds, two side foot C1 chamfers and the center height tolerance of ±0.02 mm.
Standard supports also specify A ±0.05 mm; A is not the center height.
These 149 callout records remain `not_modelled`. They do not establish a
fillet fit, a manufacturing tolerance check or a geometry proof.

The independent reader validates pending SHA orders against the p.303 tables
before reporting missing geometry. Alternate ordering numbers such as 1220
are exact table keys (D12, H20), not free height options. Unlisted numbers,
material/size combinations and separate alterations are rejected with the
catalog rule. Steel No.6 and the SHAD/SHAKD spelling receive explicit unresolved
ordering-conflict messages; neither is accepted or silently aliased.

`src/cast_check.py` prepares independent runtime rows for every printed p.303
standard/wide table dimension. Supplied probes are compared with the source;
missing probes are GAP rows. Printed masses select the material-specific
column and remain GAPs until a density for that material is cited. A dash in
T1 creates no numeric dimension. Material and surface finish each have a
separate GAP row: nominal geometry does not verify an alloy or coating. The
printed no-finish dash is retained as NONE, not treated as a measurement. This module does not enable SHA insertion or
establish geometry coverage; the recipes and probe integration remain pending.

`src/cast_proof.py` prepares a separate diagnostic front-view calibration for
all 25 standard ordering numbers and six wide sizes on p.303. Its clips and
outline strokes were inspected from the catalog vectors, not copied from a
neighboring series. The shared schematic is distorted: for SHA10, the
L/H1 calibration gives an x/y scale ratio of 0.75720; for SHAN10, 0.88145.
The notes report each size's own ratio and half-stroke uncertainty when an
outline is supplied. No anisotropic rescaling, measured step inset or
back-solve is claimed. This preparation does not enable insertion or provide
an actual built overlay; SHA recipes and their face probes remain pending.

The inserting SHST and SHWT checkers also expose independent material and
finish selections as runtime GAP rows for every supported type. They read
the ordering tables in `data/`, rather than inserted body properties or
parametric tables. Neither an alloy nor a coating can be established from
nominal geometry. These declarations are retained even if geometry is
missing; they do not count as passed dimensions.
