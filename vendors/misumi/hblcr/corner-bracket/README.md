# MISUMI HBLCR5 three-way corner bracket

Version 0.1.0 supplies a named SolidCraft recipe and reader for `HBLCR5-B` (black cap) and `HBLCR5-S` (gray cap), the
three-way corner bracket for HFS5 series extrusion (20 mm square, 6 mm slot). The two codes draw the same bracket.
Source: MISUMI FA catalog 2019 US, printed p.2703 (right half of `2019_US_2702.pdf`), cited in `sources.toml`.

What is printed and modeled: the 19 x 18 x 19 mm outline, the 2 holes of 10 mm and the 3 holes of 5.1 mm (diameter and
count). The product table (mass 25 g, screw BCB5-15, 3 screws, allowable load 676 N) and the cap's printed values (edges 30, 20 and 20 mm,
2 mm wall) are recorded in `data/` and not modeled. The product table is checked against the
catalog text by `tools/table-check`; the drawing labels are not table cells.

Scaled from the drawing, not printed: the wall, 2.3 mm, which is how long each of the five holes is (`data/scaled.csv`).
The drawing shows 2.35 to 2.9 mm: on the Back Side view at both 10 mm holes and at the edges of the open side, on the Front
Side view at its top hole. The smallest is taken, rounded down. The wall behind the screw hole facing the open side is not
drawn and is taken to be the same. Measure the bracket before choosing a screw length: the model is solid behind each hole,
where the real casting is hollow.

Appearance, approximate (never dimension-checked): hole positions (face centers), and the solid block itself, which stands
in for the hollow casting. The page draws outer edges rounded without a radius; the block has sharp edges.

Left out, with the reason:

| Item | Reason |
| --- | --- |
| HBLCR6-B and HBLCR6-S | 6 series (30 mm extrusion): outside this lane's HFS5 scope |
| HBLCS5-B two-way corner bracket and HBLCD5-S stainless set | different parts on the same page |
| Cap for corner brackets and BCB5-15 screws | separate catalog items; printed values only recorded |
| OpenBuilds cube and billet angle corner connectors | no MISUMI US table; this lane uses no other maker's pages |

Version 0.1.1 lists every catalog item as a row of `sources.toml` and records the cap's 30 as what the drawing dimensions, an edge,
not a distance across the corners. No part or accepted code changed.

Version 0.1.2 makes the screw holes and the access holes one wall long (2.3 mm, scaled); they ran to the block center and 4 mm.

Not made, endorsed or checked by MISUMI.
