# HIWIN QE quiet low-profile guideway

`hiwin.qe.guideway` 0.2.2 models blocks and assemblies of one through
four blocks. Source: HIWIN Linear Guideway G99TE24-2410 (2024), chapter 2-6,
printed pages 108-118. The guarantee level is in `PROVENANCE.md`. Not made, endorsed or checked by HIWIN.

## Coverage

Thirty block rows cover QEH square top mounting A and QEW flange mounting
A/B, short S and standard C loads, sizes 15/20/25/30/35. Assemblies use
R mounting and lengths 100-4000 mm. Standalone EGR rails belong to
`hiwin.eg.guideway`; p.108 prints EGR, with no QER ordering code. Stainless M applies
only to size 15, with rails up to 2000 mm (p.56 note 4). Block preload is Z0/ZA and assembly preload also permits ZB;
accuracy is C/H/P, with SP/UP for assemblies. Rail set suffixes (II, III,
IV and up, p.108 note 1) do not change the shape and are not stored on the part. ZZ/DD/KK protection selects the printed envelope; RC changes nothing on the model.

All five recipes use the same split-block construction: steel body, two end caps,
two seals and a grease nipple. The steel retains nominal mounting bores and the side step on the left face
seen from the grease nipple end.
Cap and seal widths, rail clearances and hardware shapes are appearance, approximate.
Rails have nominal through holes and counterbores, repeated by a feature pattern. Assemblies place blocks
in equal length cells for display. These arrangements are not installation guidance.

The page draws one side face of the block with its lube ports; the ports on the opposite side face are mirrored from it (approximate). The bores in the two end faces, under the grease nipple and the end plug, are drawn without a diameter or depth: the small sketch for the moment M_R on pp.116 and 117 shows the open port, H2 gives its height, and their size in the model is approximate.
Drawn on pp.116-118 without a size and not modeled: the shallow recesses along the top face of the block, the two cross-recessed screws in each end face (the model has only a small block for their projection), the plug opposite the grease nipple, the tap drill with its point below the threads of QEH blocks, and the chamfers at the mouths of the threads and the rail holes.

## Shape revisions

A part saved in a design keeps the shape it was inserted with, also after a link update; insert the code again for the
newest shape (`docs/designs.md`, "Shape revisions"). All five designs:

- 1: as first released; the blocks step in below T on both sides.
- 2 (0.2.0): the blocks step in on the left side only, seen from the grease nipple end, as pp.116-118 draw them. From 0.2.1 the
  step is as deep as drawn, 0.3 mm on `QEH` and 0.5 mm on `QEW`, where revision 1 and 0.2.0 have 0.2 mm.

## Checks

The checker reads cited catalog data independently of the design tables.
It measures rail D, h, d, P and E from the rail body, including in assemblies,
and block mounting patterns, blind depths and clearances from their bodies.
Missing measurements fail. Offline regressions exercise all 21 previously
reported assembly rail failures, malformed inspection replies and dimension defects.
Host geometry verification runs in CI: the results are in `checks/`, and the
`PROOF-*.md` pages compare two blocks with the catalog end views.

`codes.txt` samples all 120 shared block/protection configurations and every
assembly size, topology, material and suffix, plus endpoint lengths for each type.
Exhaustive grammar tests run without building geometry.

## Gaps

T is measured on the left side step, seen from the grease nipple end (a step on the
right fails), and T1 on the flange underside, independently of mounting-hole depth.
The side setback is appearance, approximate.
Limits (end views drawn at size 30): the step leaves the side face on a 45-degree slope (0.3 mm on p.116; 0.5 mm with a round on
pp.117-118), and the block has 1.5 mm chamfers on both top edges (pp.116-118). The model has a square step and square top edges.
L is measured between outer seal ends, L1 between steel end faces, and G from
the seal end to the nipple tip. Both seal extensions are checked independently.
Printed masses remain GAPs: no density is
assumed. Cut lengths follow the shared EG rail rule (p.108; p.56 Eq.2.2):
ceil(length/P) holes, equal ends with 0 < E <= P/2. Standard lengths keep
their printed counts. End counterbores that touch or break out are refused.
U mounting is not_modelled: pp.108-118 print no U hole dimensions; see also
p.53 Table 2-2-15 and pp.56-59. End-view references are cited, but their schematic projections
include rail and hardware; no matching model outline proof is claimed.
The rail outline is measured from the size-30 p.116 end view and scaled to the other sizes’ printed WR and HR as appearance, approximate.
Flanges, block raceways, seals, nipples, end caps, retainers and balls are simplified
or absent. These limitations prevent a claim of full catalog conformity.

## Out of scope

Special E geometry needs a customer drawing. Bottom mounting T has no dimension
table in this chapter. More than four blocks per rail is refused as
not modeled. Each block is centered in an equal length of the rail, which
must hold its maximum length (p.114); a set that does not fit is refused. The
grease fitting refuses no set. Unlisted sizes, square bottom mounting B, stainless
above size 15 and invalid ordering combinations are refused with the catalog rule.

Cap ports follow pp.116–118: K1 locates top ports from the mounting row;
K2 locates side screws from the steel-body ends. H2 and H3 descend from
the top to end ports and side screws. Both ends of every block are checked.
Port diameter (1.2 mm) and depth (0.8 mm) are appearance, approximate.

The exterior recipes use the measured p.116–117 cap corner transitions and the
p.117 steel flank slope. QEW caps are narrower than the steel flange; the
printed W, H, H1, N, T, T1 and mounting pattern remain authoritative. Corner
curves are represented by chamfer chords, and the lower flank is simplified.
These drawn-only exterior features are appearance, approximate, scaled from
the size-30 artwork; they are not additional printed dimensions.
