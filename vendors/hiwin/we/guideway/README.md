# HIWIN WE wide linear guideway

Rails, blocks and rails with blocks of the four-row wide HIWIN WE series, sizes 17, 21, 27, 35 and 50, from the HIWIN
Linear Guideway catalog G99TE24-2410 (2024), chapter 2-3. Page numbers here are the printed ones.

The guarantee level, the checked SolidCraft versions and every source are in [PROVENANCE.md](PROVENANCE.md). CI builds the
designs and runs the checks.

## Ordering codes (p.62)

| Part | Code | Example |
|---|---|---|
| Block | `WE` `H`/`W` size `C` `A`/`C` preload accuracy [`+ZZ`/`+KK`/`+DD`] | `WEW27CCZ0H+ZZ` |
| Rail | `WER` size `R`/`T` length accuracy [`+RC`] | `WER35R1000P` |
| Rail with blocks | `WE` `H`/`W` size `C` `A`/`C` count `R`/`T` length preload accuracy [matched] [options] | `WEW17CC2R1000ZBUPII+KK+RC` |

- `H` is the square block (`CA`, p.73), `W` the flange block (`CC`, p.74). `R` rails are bolted from the top, `T` rails
  from the bottom (p.75).
- Blocks sold alone take preload Z0 or ZA and accuracy C, H or P. Rails sold alone have no preload field and take
  accuracy C, H or P. ZB, SP and UP belong to rails with blocks.
- Rail length is 100 to 4000 mm with equal end distances (p.72, Eq.2.3). Where an end hole would touch or cross
  the end face, the rail gets one hole fewer and a note with its E, which is then above the P/2 of p.72.
- Input choices list the family-wide values on p.62; the reader enforces these part-specific restrictions.
  `SS` names standard protection (no suffix in the ordering code, p.68); `NONE` means no rail option.
- The roman numeral counts matched rails (none for one rail). One rail is drawn.
- Refused: special `E` blocks and rails, repeated or conflicting options, `RC` on a lone block, and blocks that do not
  fit on the rail at their maximum protected length (p.69).
- Blocks are spaced evenly along the rail. On a short rail they move apart, up to the rail ends, until the gap holds the
  grease fitting G (pp.73-74) plus 5 mm. The fitting refuses no set.

## Designs

| Folder | Parts |
|---|---|
| `parametric/we-rail` | top-bolted rails |
| `parametric/we-bottom-rail` | bottom-bolted rails |
| `parametric/we-carriage` | blocks, and rails with blocks |

Standalone rail designs use one configuration per size. The reader sets length, equal end distance and hole
count from the p.72 length rule; a feature pattern repeats the nominal mounting holes at the printed pitch.
Lengths are parameters rather than enumerated configuration rows.

## Shape revisions

- 1: as first released; both side walls of a block step in below T.
- 2 (0.2.0): the side walls as pp.73-74 draw them: the step is on the left side only, seen from the grease nipple end (-X of
  the model), and the right wall is flush with W/2. New input gets it; a part saved earlier keeps its walls.

## What is modeled

- Rails: a rectangular section WR x HR with nominal holes (counterbored for `R`, blind for `T`).
- Blocks: the printed envelope (W, H, H1, L1, L), the side-face height T of the left wall (seen from the grease nipple end; the right wall has no step and is flush with W/2) and flange thickness T1, the rail channel, every mounting hole with its
  nominal thread diameter and square-block thread length l, the top lubrication ports (K1), the side screw recesses (K2, H3) and the grease nipple
  (G, H2).

T runs from the top to the side step of the left wall, never to a hole bottom. Flange outer holes pass through to T1; middle holes end blind above the rail channel. Only square blocks print a thread depth (M x l).

The middle holes of WEW17CC and WEW27CC are measured from the drawing on p.74: thread 3.5 mm deep with a 6 mm pocket to 6 mm, and thread 5.6 mm
deep with a 9.5 mm pocket to 9.5 mm. Up to 0.1.6 their threads were 6 and 10 mm deep. Blocks saved earlier get the corrected holes when their link
is updated, because a screw chosen for the deeper hole bottoms out before it clamps: check the length of the screws you chose for these holes.
The middle holes of WEW21CC, WEW35CC and WEW50CC have no drawing at their scale. They are modeled as deep as the outer holes and may be too deep:
check the screw length on the real block.

Approximate, not checked: side setbacks, the simplified flange corner between T and T1, blind drill extensions, tap drill and clearance bore diameters, grease nipple, screw and port diameters, and the
width of the flange block's lower body and end caps (taken as W of the square block of that size; the p.74 views of
sizes 17 and 27 measure 49.4 and 61.4 mm against 50 and 62 mm). The steel between the caps is drawn at least 0.5 mm
clear of the outer flange holes, which makes it narrower on sizes 17 and 35 (48 and 98 mm); HIWIN does not print this
width or clearance. The sculpted outline, raceways,
reinforced caps and bolts are not modeled. Standard R-rail bolt caps use the printed diameter and thickness, with approximate top-flush placement. Their undeformed diameter exceeds the counterbore; press-fit deformation is not modeled.
The p.69 Table 2-3-13 bolt caps are included with R rails independently of RC;
their diameter and thickness have independent measured rows at every mounting station on rail checks.

The two end-face lube ports, under the grease nipple and the end plug, are not cut as bores. The page draws one side face of the block with its lube ports; the ports on the opposite side face are mirrored from it (approximate).
Drawn on pp.73-75 without a size and not modeled: the two screws in each end face, the two small round recesses above them (sizes 27, 35 and 50), the plug opposite the grease nipple, the relief along the rail base, the chamfers at the mouths of the rail holes, and the tap drill with its point beyond the thread depth h of WER-T rails.

## Checks and gaps

`src/check.py` measures the inserted part (body bounds, cylinder walls, planar faces) against the printed rows in
`data/`. Masses (block kg, rail kg/m) are declared gaps: the catalog states no material density. No printed value has
been back-solved and no conflict between printed values is declared.

`src/proof.py` overlays the p.75 end view on `T` rails and the p.73/p.74 end views on blocks.
For `R` rails, diagnostic clips use the visible rail portions in the p.73 block end views.
The block occludes the bearing interface and block edges remain inside the clips; these are not complete
rail-section comparisons. Sizes 35 and 50 retain size 27 artwork and its own WR/HR calibration.
No geometry is derived from these clips.
The p.75 view is generic: no size is designated. Calibration with the requested row is diagnostic only;
it cannot establish the drawing scale independently or supply drawn-only geometry for that size.
Block comparisons use the steel body front face at center minus L1/2: the proof runner reads existing face
edges rather than cutting an interior section. The catalog prints end
views for some sizes only; other sizes are compared with the shared artwork, and the proof notes state the scale ratio.

End seals are separate bodies at both ends of each block. Their thickness t1
is printed in S1 p.68 Table 2-3-11 and checked from body bounds. Their profile
follows the simplified end cap (appearance, approximate). The seals lie inside
the printed L envelope; bottom seals and double-seal detail remain omitted.
Bottom seals are included in standard protection in the catalog (p.68), but
are not modeled; the checker reports this as a GAP.

ZZ and KK include separate front and back scraper bodies. The p.69 Table
2-3-12 thickness t2 is measured independently for every scraper, together with
its seating against the outer seal. Scrapers lie inside L; their undimensioned
profile follows the simplified end cap (appearance, approximate). SS and DD
have no scrapers. Protected configurations use a separate suppressed-feature
variant so absent scrapers never require zero-thickness solids.
