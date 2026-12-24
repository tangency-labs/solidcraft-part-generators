# HIWIN EG low-profile guideway

Version 0.2.5. CI builds and checks the codes in `codes.txt` (records under `checks/`); the guarantee level is in `PROVENANCE.md`.

Catalog: HIWIN Linear Guideway G99TE24-2410 (2024), section 2-2,
printed pages 44–59 (PDF page = printed + 3). Data is retained from the workbench; the 500 mm assembly refusal is corrected
by the printed nonstandard rail rule. Python parses catalog data only;
SolidCraft constructs geometry from the parameterized recipe.

The rail reader accepts R top-mounted rails with catalog lengths, C/H/P
precision and the EG15 stainless option. Hole count and symmetric end distance
follow p.56 Eq.2.2 with E <= P/2. Es applies to standard lengths only.
Where the pitch would put an end counterbore into the end face, the rail gets
one hole fewer and a note with its E, which is then above the P/2 of p.56.
Special rails and accessories require separate geometry and are refused.

The block and assembly reader accepts the p.45 ordering fields for all five
sizes, EGH top mounting and EGW top or bottom mounting, with one or two blocks
per rail. The blocks must not be longer than the rail. The drawn gap between
neighbors is the grease fitting G (pp.57-59) plus 5 mm where the rail has room, otherwise the room
there is. The fitting refuses no set: p.50 also allows it at the other end or on the side. Interchangeable blocks permit Z0/ZA and C/H/P; matched assemblies
also permit ZB and SP/UP. Stainless is limited to EG15C. Special drawings,
accessories and multi-rail sets require separate geometry and are refused.
The recipe supplies catalog envelopes, nominal mounting bores and approximate
end extensions. A lubrication fitting envelope retains the printed G extension
and H2 center height; its square 1 mm transverse shape is appearance, approximate.
The checker measures G against the end-cap face and H2 against the steel top;
missing or shifted fitting geometry fails these rows. K1/K2 ports are cylindrical
cuts in each end extension, with H3 locating the side-port axis below the steel
top. Port diameter and depth are appearance, approximate (1 mm); only the
printed axis positions are dimension checks. Missing, duplicate or shifted
port axes fail those checks. CI checks the listed codes and their refused examples. A declared GAP is a value that is shown and not matched.
No manufacturer CAD or photographs are included. See `not_guaranteed` for what is not checked.

The two end-face lube ports, under the grease nipple and the end plug, are not cut as bores. Side lube ports are cut on one side face only, the one the page draws.
Drawn on pp.57-59 without a size and not modeled: the two shallow recesses along the top face of EGW blocks (EGH blocks have theirs), the tap drill below the threads of EGH blocks, and the chamfers at the mouths of the threads and the rail holes.

## Shape revisions

A part saved in a design keeps the shape it was inserted with, also after a link update; insert the code again for the newest shape
(`docs/designs.md`, "Shape revisions"). `eg-guideway`:

- 1: as first released; the tapped holes of `EGW-SA` and `EGW-CA` stop at T (5, 7, 7.5, 7, 10 mm), the ledge on the side face.
- 2 (0.2.0): those holes are tapped through the flange to its underside T1 (7, 9, 10, 10, 13 mm; p.58) and open into the drawn clearance
  pocket, 1.375 M in diameter; the waist of the size-20 rail is 15.0 mm instead of 14.3 (p.46). `EGH`, `EGW-SB`, `EGW-CB` and the other
  rails are unchanged. From 0.2.2 the same revision also gives `EGH` blocks their side step on the left side only, seen from the
  grease nipple end, as p.57 draws it. From 0.2.3 that step starts at the printed T (6, 7.5, 8, 9, 10 mm for sizes 15 to 35), where
  revision 1 has it 6.0, 6.8, 8.0, 9.9 and 11.4 mm below the top, and `EGW` flanges get their left step at T (5, 7, 7.5, 7, 10 mm;
  pp.58-59).

Diagnostic overlays cover each rail size and each EGH/EGW block size. Block
overlays use the front section for the ordered mounting type. Printed W and
the difference H−H1 establish two independent scales; the outline and raster
use these scales together and report their ratio. The section is at the steel
front face X=−L1/2, with its vertical center at (H+H1)/2. Top-view registrations
remain available in the proof module. These diagnostic overlays do not prove
omitted raceways or approximate corner contours. The public proofs are
the `PROOF-*.md` files.

EGW steel uses printed flange thickness T1 and drawn-only straight wall
endpoints from separate p.58/p.59 artwork, with two-axis uncertainties in
data/egw_walls.csv. Straight vertical corner connectors replace undimensioned
curves (appearance, approximate). T1 is independently measured between faces;
missing geometry fails rather than becoming a GAP. No mass match is claimed.

U rail mounting is refused as `not_modelled`, including in assemblies.
The supplied catalog p.53 Table 2-2-15 distinguishes EGR15U and EGR30U
bolt and cap sizes, but pp.56-59 do not print U counterbore diameter, depth
or through-hole diameter. Cap dimensions cannot establish the hole geometry.

Rail and seal-lip profiles are approximate measurements of the S15 p.58 size-25 schematic, scaled to each size’s printed WR and HR; existing block outlines retain their printed W and H datums.

The front views (pp.57-59) draw the ledge of height T on one side face only, the left seen from the grease nipple end.
From shape revision 2 both `EGH` and `EGW` blocks have their step on that face, starting at the printed T: 45 degrees, 0.30 mm
deep on `EGH` (p.57) and 0.70 mm on `EGW` (pp.58-59) at size 25, scaled with W for other sizes. An `EGW` block of revision 1 has
no step, so do not use it to tell the two sides apart.

Limits (pp.58-59, size 25): the drawn `EGW` step has a round in the lower half of its 45-degree slope and a rounded bottom corner
at T1, and the right flange edge has a 0.5 mm bottom chamfer. None of these three is modeled.

Configuration rows picked in the model (not through a code) draw shape revision 1: the `EGW-SA`/`EGW-CA` holes stop at T, and
the two-block sample rows place the blocks closer together than a code does (spacing is an illustration).

The EGH side step uses the p.57 vector offsets 84.9966 to 85.3994,
scaled against the 64.4233-point block width. EGW top corners use the
p.58 1.2771-point corner against the 93.2313-point width and 33.1419-point
steel height. These are drawn-only measurements, not printed dimensions.
The p.57 and pp.58-59 artwork is closest to size 25; other sizes scale
these details to printed W and H-H1. The flange top measurement probe
is inside the top corner so it selects the horizontal mounting face.
