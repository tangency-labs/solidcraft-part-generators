# HIWIN MG miniature rail sets

Version 0.1.0 draft recipe port of MGN7/9/12/15 C/H, with one to four blocks.
Source: HIWIN Linear Guideway G99TE24-2410 (2024), printed pp.78, 82, 85, 88.
Catalogue rows are retained unchanged in data/. No manufacturer CAD or images are included.

SolidCraft builds the design from parametric/mg-set/mg-set.recipe.json; Python only
reads catalogue requirements and checks inserted geometry. Derived reader tables are
reproduced with tools/tables. Preview and public check evidence await CI.

This draft is incomplete and is not Checked. The block is an envelope with a rail
clearance and nominal cylindrical mounting holes. Raceway profiles, end regions,
nipple bodies, bolt caps and full printed dimension checks remain gaps. Nominal
lubrication bores now use printed Gn and H2; their 1 mm blind depth is
appearance, approximate. Mounting-hole depth and rail counterbore depth are
measured independently from planar floors.
The caps sample lines are retained and accepted by the checker; cap insertion is
not yet implemented and is reported as a diagnostic GAP.
Special blocks/rails, MGW and other sizes are outside the implemented design.
See LANE-NOTES.md for the outstanding source and modelling audit.
