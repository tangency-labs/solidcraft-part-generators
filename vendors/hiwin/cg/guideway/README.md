# HIWIN CG heavy-load ball linear guideway

Catalog: HIWIN Linear Guideway, G99TE24-2410 (2024), chapter 2-8,
printed pages 130–149. Dimensions come only from the supplied public catalog.

Version 0.1.0 is registered for CI validation. It is incomplete and has no
Checked guarantee. No SolidCraft geometry or drawing match has passed locally.

The `cg-block` recipe provides all 42 printed block configurations' envelopes,
rectangular rail clearances (appearance, approximate), and nominal mounting
holes. CC/HC outer mounting holes use the printed T1 axial span from
page 148; center holes retain their separate depth into the clearance. The
exterior flange underside is unfinished, so the hole span alone does not
establish a passing flange-thickness measurement. Other printed block
features remain unfinished. The `cg-guideway`
recipe provides all six rail sizes, top counterbored and bottom blind nominal
mounting holes, and every standard length permitted by printed page 144.
Each standard length selects a configuration that suppresses unused stations;
spacing and both end distances remain the printed values. Internal raceways
remain unfinished. Neither recipe contains fillets or invented radii.

Assembly geometry, DD seals, cover strips, reinforced caps, grease nipples and
end caps remain unfinished or not modeled. The Python checker inventories
printed dimensions independently from `data/`, never from design tables.
Standard rail bolt-cap diameter and thickness are inventoried from page 141,
table 2-8-17, for all six sizes. Plain top-mounted rails and assemblies require
these measurements; bottom-mounted rails, CS and RC do not use these standard
cap requirements. Cap geometry is not modeled and these requirements fail.
Missing measurements fail; printed masses are GAPs without a cited density.
Block-only checks compare measured envelope height with the printed difference
H-H1. That difference does not establish either assembly datum separately.
Nominal threaded holes do not establish thread pitch. Assembly codes remain in
`codes.txt` so CI exposes their missing recipe support instead of hiding it.

`src/proof.py` defines bottom-rail end-view overlays for all six sizes on
printed page 149. Two-axis scale ratios and half-stroke uncertainty are in
`data/end-view-scales.csv`. No drawn-only value was fitted or back-solved.
Block, top-rail and assembly overlays still require implementation.

See the repository's LANE-NOTES.md and LANE-TESTS.md for implementation status
and the permitted offline validation results. Preview and real geometry
checks require CI. Nothing here claims that this is a finished, correct part.
