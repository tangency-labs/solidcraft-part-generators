# HIWIN CG heavy-load ball linear guideway

Catalog: HIWIN Linear Guideway, G99TE24-2410 (2024), chapter 2-8, printed pages
130-149. Dimensions come only from that public catalog.

Version 0.1.0 is registered for CI validation. It has no Checked guarantee yet:
no SolidCraft geometry or drawing comparison has been run locally.

## Designs

| Ordering code | Design | Model |
|---|---|---|
| `CGR25R280P` | `cg-guideway` | rail, top counterbored or bottom blind holes |
| `CGH25CAZ0C` | `cg-block` | one block, optionally `+DD` |
| `CGH25CA2R460ZAC` | `cg-assembly` | rail with any number of blocks |

`src/recipe.py` writes the three recipes, design manifests and code readers from
`data/` and `src/reader/`. Run it after editing either; a test fails when a
committed file is stale.

## What each printed block dimension is in the model

| Label | Feature |
|---|---|
| H, H1, N, W | top and bottom of the block over the rail base, side face to rail side |
| B, B1, C, C1, M, l | mounting hole positions, nominal diameter and blind depth |
| L, L1 | end faces, and the body between the end cap steps |
| G, H2 | grease nipple length beyond the end face and its axis below the top |
| K1 | top lubrication port from the nearest mounting hole |
| K2, H3 | side lubrication port from the body end and below the top |
| T | height of the full-width ground side face |
| T1 | flange underside (CGW) above the bolt-head pockets |

Rails carry WR, HR, D, h, d, P, E and L; bottom-mounted rails carry the thread
diameter and depth of page 149. Standard lengths follow page 144,
L = (n-1)P + 2E. Special E lengths need their own drawing and are refused.

## Checks

`src/check.py` reads `data/` itself and measures body bounds, planar faces,
cylinder axes and circular edges. Masses, thread pitch, rail hole caps and cover
strip jigs are declared gaps, never passes.

`src/proof.py` overlays block end views (pages 145-148) on a mid-block section
and bottom-mounted rail ends (page 149). Each page draws one schematic view for
several sizes, so the overlays are diagnostic. Horizontal to vertical scale
ratios run from 0.87 to 1.09 on the block views.

`src/end_projection.py` provides a separate local end-view wireframe overlay
for blocks, rails and assemblies. Call `write_overlay(code, measurement,
geometry, pdf, output)` with the inserted part's `inspect.measure` reply and a
mapping from every measured body name to its `model.edges` reply. Missing bodies
are refused. Use the full catalog PDF and a local proof output directory; the
SVG contains source vectors and must never be committed. Alternatively, call
`write_from_build(build, pdf, output)` with an existing proof build record; it
queries every body in the inserted host for its measured edges. The overlay projects
all measured X/Z edges, including hidden edges, using the same two-axis source
calibration and mean isotropic scale. It reports scale ratio and half-stroke
uncertainty. It does not claim a silhouette match. Block-only projections omit
the rail drawn in the source. Unlike the shared section runner, it includes all
assembly bodies; it still needs actual inserted geometry from CI.

Not modeled or approximate items are listed under `not_guaranteed` in
`generator.toml` and in `sources.toml`.

The plain rail outline is measured from the size-20 proportions on p.149, and the seal-lip channel from the CGH35 proportions on p.145; other sizes scale these points to printed WR and HR while keeping printed block W and H.

These profiles are appearance approximations, not dimension checks. The channel
has explicit additional side and crown clearance in data/profile-allowance.csv.
Flange underside contour measurement and full block overlay validation remain
incomplete; this change is not ready for geometric review.
