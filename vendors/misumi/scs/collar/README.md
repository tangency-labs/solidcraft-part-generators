# MISUMI US shaft collars

`misumi.scs.collar` 0.1.0 inserts slit standard, split standard, two- and
three-hole counterbored mounting, two-hole through mounting, and bearing fixing
shoulder collars. Sources: MISUMI FA catalog 2019 US, pages 332, 334, 337,
338 and 347. Status: needs review. Not made, endorsed or checked by MISUMI.

## Coverage

Codes use `TYPE<D>-<B>`, or `TYPE<D>-<Ds>` for shoulder collars.
The six design templates list only their modeled ordering types. Materials and
finishes follow the cited availability columns; no additional options or
alterations are accepted. `codes.txt` caps geometry samples at 200; exhaustive
printed ordering combinations are checked offline against the reader tables,
recipe rows and checker. The recipes have 271 rows, so the geometry sample cap
cannot cover every row. See LANE-NOTES.md for that limitation.

## Checks and gaps

The checker independently reads `data/` and measures the envelope, bore and
identifiable cylinder patterns. Missing measurements and manufacturing features
remain declared GAP rows. No mass or density is assumed. Geometry checks,
preview and public proofs must be produced by CI or on a build machine.
No Checked or drawing-match status is claimed.

## Out of scope

Threads, edge chamfers and accessories are omitted. Perpendicularity, roughness,
material properties and finishes are not verified. Bore deviations use their
midpoints and slit endpoints use the printed lower bound. Drawing overlays do
not establish every size's undimensioned geometry.

Economy E-/C- codes are refused by this library. The supplied catalog pages
do not establish their US availability; the separate lookup audit was unavailable
for independent review and cannot establish dimensional interchangeability. Tapped
mounting and urethane collars are not modeled. Parenthesized slit alternatives,
p.337 ambiguous availability, p.338 D18 ordering conflicts and p.347 aluminum
availability conflicts remain refused with their catalog reasons.
