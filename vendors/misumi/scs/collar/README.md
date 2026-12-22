# MISUMI US shaft collars

`misumi.scs.collar` 0.2.1 inserts slit standard, split standard, two- and
three-hole counterbored mounting, two-hole through mounting, and bearing fixing
shoulder collars. Sources: MISUMI FA catalog 2019 US, pages 332, 334, 337,
338 and 347. Status: needs review. Not made, endorsed or checked by MISUMI.

## Coverage

Codes use `TYPE<D>-<B>`, or `TYPE<D>-<Ds>` for shoulder collars.
The six design templates list only their modeled ordering types. Materials and
finishes follow the cited availability columns; no additional options or
alterations are accepted. `codes.txt` has 200 geometry samples over all designs
and 19 more, so that every row of the through mounting design is built; exhaustive
printed ordering combinations are checked offline against the reader tables,
recipe rows and checker. The recipes have 271 rows, so the samples do not cover
every row; a test compares every number of every row with `data/`.

## Checks and gaps

The checker independently reads `data/` and measures the envelope, bore and
identifiable cylinder patterns, nominal clamp-thread major diameters, slit width W,
relief endpoint Z, screw-seat position Y, body width b and separate mounting
counterbore depths t. For the counterbored collars it also measures that every screw seat is open to the
outside: the distance between its straight walls and its width where it leaves the outside diameter are
both d2 (2019 US p.337). Plane distances come from inserted face centroids and
normals, never from recipe parameters. Missing or ambiguous measurements of modeled features fail. Chamfer radial and
axial legs are measured separately from exact model.edges samples at each printed edge.
Unmodeled accessories and manufacturing annotations remain declared GAP rows. No mass or density is assumed.
Every code in `codes.txt` passes the spec check on SolidCraft 0.55.0, 0.57.0 and 0.64.0.
No drawing match is claimed: the catalog prints one schematic for all sizes, so its bore and slit
proportions differ from most rows. [The SCS18-12 proof](PROOF-SCS18-12.md) lists that difference.

## Shape revisions

A part saved in a design keeps the shape it was inserted with, also after a link update; insert the code again for the newest shape
(`docs/designs.md`, "Shape revisions"). `scs-counterbored` and `scs-three`:

- 1: as first released; each mounting screw seat is a closed round counterbore of diameter d2.
- 2 (0.2.0): each seat is d2 wide and open to the outside of the collar, as drawn on 2019 US p.337 (`SCSG`, `PSCSG`, `SSCSG`,
  `SCSGT`, `PSCSGT`, `SSCSGT`, every size). Seat depth t, pitch P and hole d1 are unchanged. The clamp screw goes
  in from the right, seen from the seats with the slit down; revision 1 has it mirrored, from the left.

The other four designs have no correction and no revision.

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

The table check compares 2,234 of 2,550 cells in the mapped columns of all five dimension
tables with the catalog PDFs and reports no findings. [The cells it does not compare](TABLE-CHECK-NOTES.md) are listed,
and two cells are exempt as a cited misprint (`data/conflicts.csv`).

Version 0.1.1 corrects how codes are read; no printed ordering code changes. The hyphen before the width is required, as printed
(SolidCraft read `SCSG68` as `SCSG6-8`, which the checker refused); a code without it is refused with the code it stands for
(`SCSG68: did you mean SCSG6-8?`). A refused size now lists the widths its catalog page prints, in
the same words from SolidCraft and the checker, and a code such as `SCSG12-999` is answered by the counterbored collar (p.337), not by
the slit one.

Version 0.1.2 corrects one table cell: p.332 leaves the counterbore radius R empty for D8, B8, and the data said 3. Those
codes were already refused for their parenthesized values, so no part changes.

Version 0.2.0 opens the mounting screw seats of the counterbored collars to the outside, as p.337 draws them. Before, a wall 0.25 to
2.00 mm thick closed the seat (D50, B22 already broke through by 0.25 mm). The table values did not change.

Version 0.2.1 corrects the two mounting holes of the through mounting collars D13, B15 (`SCSM13-15`, `PSCSM13-15`, `SSCSM13-15`):
5.5 mm as printed on 2019 US p.338 (S is one cell for B12 and B15), where the model had 6.6 mm. A part saved in a design gets
the correction with its next link update; no shape revision keeps the wrong holes. The checker now measures the side of the clamp
screw from the bore axis with its sign; no model had it on the wrong side.
