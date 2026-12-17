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
identifiable cylinder patterns, nominal clamp-thread major diameters, slit width W,
relief endpoint Z, screw-seat position Y, body width b and separate mounting
counterbore depths t. Plane distances come from inserted face centroids and
normals, never from recipe parameters. Missing or ambiguous measurements of modeled features fail. Chamfer radial and
axial legs are measured separately from exact model.edges samples at each printed edge.
Unmodeled accessories and manufacturing annotations remain declared GAP rows. No mass or density is assumed. Geometry checks,
preview and public proofs must be produced by CI or on a build machine.
No Checked or drawing-match status is claimed.

## Out of scope

Clamp threads are nominal major-diameter cylinders; helices and accessories
are omitted. Thread engagement depths are appearance, approximate because the
catalog does not print them. The printed chamfers C on the outer and bore edges are modeled. The
unlabeled bevel on the shoulder tip (2019 US p.347) has no printed size and is
not modeled. Perpendicularity, roughness,
material properties and finishes are not verified. Bore deviations use their
midpoints and slit endpoints use the printed lower bound. Drawing overlays do
not establish every size's undimensioned geometry.

Economy E-/C- codes are refused by this library. The supplied catalog pages
do not establish their US availability; the separate lookup audit was unavailable
for independent review and cannot establish dimensional interchangeability. Tapped
mounting collars SCSW, PSCSW and SSCSW are refused because their M1 mounting
threads are not modeled (2019 US p.338); urethane collars are not modeled. Parenthesized slit alternatives,
p.337 ambiguous availability, p.338 D18 ordering conflicts and p.347 aluminum
availability conflicts remain refused with their catalog reasons.

The three-hole drawing dimensions Z only on the 2-Hole Type; three-hole Z is a declared gap.

## Catalog table comparison

The edition-pinned table map covers portions of all five dimension tables.
[Findings and exact unchecked cells](TABLE-CHECK-NOTES.md) record the remaining
comparison and coverage failures, including the through-hole S discrepancy at
D=13, B=15. No clean table-check pass is claimed.
