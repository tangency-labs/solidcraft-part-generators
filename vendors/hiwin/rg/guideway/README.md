# HIWIN RG guideway (draft)

Version 0.1.0 ports the registered workbench examples to SolidCraft recipes.
The independent Python catalog reader retains all source tables and refusals.
No Python geometry builder, manufacturer image, CAD or review verdict is carried over.

Rail, block and one- or two-block assemblies have separate recipe topologies.
The standalone block reader covers all 30 printed RGH/RGW rows and their SS
(default), ZZ, DD and KK lengths (120 dimensional configurations). It accepts
optional E, Z0/ZA, H/P and E2 suffixes from pp.152-153; these preserve the
standard envelope apart from the printed dust length. Special features remain
unmodeled. The rail reader computes dimensions for any numeric length from 100 through
4000 mm using p.165, including nonstandard end distances and optional E, H/P
and RC. Assembly readers compute dimensions for the supported explicit block counts
(1, 2, 3, 7 and 100), using the model-number grammar on pp.152-153. Rail reverse fields preserve size and length but
do not preserve metadata-only suffixes.

Printed dimensions come from form G99TE24-2410, chapter 2-9: model numbers
pp.152-153, length rules p.165, RGH p.166, RGW p.168, dust lengths p.161.
Design rows remain needs_review. These are envelope models, not Checked parts.

GAPs: drawn-only profiles and flange outlines; T flange thickness;
block mass and rail mass per meter with an independently cited density (printed masses are now transcribed);
like-for-like drawing overlays and public proofs. Diagnostic end-view hooks cover both series and all sizes, with explicit limitations. End-component transverse envelopes are appearance, approximate; their longitudinal
extents give the printed L independently of steel length L1. Seals, nipples, tracks
and chamfers are not modeled. Threads are nominal cylindrical bores. RGW nominal bore depth uses
printed T1 on p.168; flange thickness T is a separate unmodeled feature. Block spacing is an approximate
10 mm illustration choice. E, E2 and RC details are not modeled. Bottom-mounted
rails, RGL, RGS and RGF remain explicitly outside the modeled scope.

CI must build the recipes before any geometry claim is made. No inherited
workbench check results or preview are presented as validation of these designs.

The checker now measures rail bore and counterbore diameters, hole centers,
counts, adjacent pitch intervals, both rail end distances, counterbore depth
and all six nominal block mounting holes from faces. A standalone block does
not claim checks of an absent rail.
These measurements still require execution against built models in CI.
Unknown accessories, repeated accessories and incompatible dust codes are refused
by the independent catalog reader using pp.152-153.

Assembly N overhangs use the measured rail and block bounds on each side,
so rail width errors and block displacement cannot hide behind nominal WR.
Standalone N measures the distance between the channel wall and outer wall
on each side. B1 also measures both hole-pattern edge margins separately; an
average alone cannot establish that the mounting pattern is centered.
CI must validate the channel face selections on the built models.
Diagnostic end-view planes select the first block's front end-envelope face;
they do not establish a like-for-like outline match.

Auxiliary dimension and block mass GAP rows now identify each block separately.
Each row uses that block’s measured volume as evidence of its presence; volume
is not treated as a dimension or mass. Rail mass has one GAP row per rail.

Assembly examples with 3, 7 or 100 blocks use explicit recipe bodies named
`Block 1` through `Block n`, including separately named approximate end
envelopes. These designs avoid relying on body names assigned by a rectangular
pattern. The reader routes each of these counts to one design. Accuracy class
`C` is refused under the model-number rules on printed page 152 before the
matched-rail Roman suffix is read.

K1/K2 end-port locations, G projection, and H2/H3 axis heights follow the printed
dimension lines on pp.166/168, with independent checks for every block. Port
diameters/depths and grease fitting shape are appearance, approximate.

Proof dimension rows measure W and the top height H from the rail-base datum.
Standalone sections also measure H1; an assembly envelope includes the rail
and cannot independently establish the block underside. These rows do not
establish an outline match.
