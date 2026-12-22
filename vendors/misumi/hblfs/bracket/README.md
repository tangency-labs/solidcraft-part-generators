# MISUMI HBLFS6 and HBLFS8 tabbed brackets

Version 0.1.0 supplies named SolidCraft casting recipes and readers for HBLFS6,
HBLFSB6, HBLFS8 and HBLFSB8, including the catalog C and set suffixes.
Both rows need review: SolidCraft insertion and geometry have not been executed
in this lane. This is not a checked or drawing-matched release.

The authoritative sources are MISUMI 2019 US pp.2735 and 2777 (the right halves
of 2019_US_2734.pdf and 2019_US_2776.pdf). Alterations and sets are on pp.2736
and 2778; captured-washer screw compatibility is on p.2859. Plain and B codes
share geometry; B is black cathodic electrodeposition coating, not anodizing.
The material is ADC12. Mass uses the reviewer-specified JIS H 5302 reference
2.70 g/cm3, never a density fitted to modeled volume. Mass is a declared gap, shown as printed versus modeled and excluded from passes
and failures. The modeled casting omits the unmodeled reliefs, so it is expected heavier.

backside reliefs: not modeled (no drawing on the US page)

`data/casting.csv` records drawn-only rib, tab, curve and round measurements,
the two side scales and half-stroke uncertainty. These readings need review,
particularly the transverse tab extent and isometric rib measurement. The tab
span currently uses the extrusion's shared mouth value; independent transverse
seating evidence is still required. No dimension was back-solved.

Optional M5 cover taps have no printed pitch or depth and are not modeled.
Their printed centers are recorded as requirements, not claimed as measured
features. Screws and nuts are accessories in the data, never additional bodies.
The 6 series excludes SST, SSU and SSP on HBLFSB6. Slot values are read from the
extrusion generator's single series table; no second source of shared values exists.

`tools/preview vendors/misumi/hblfs/bracket` requires SolidCraft to create
`preview.png` from HBLFS6, following the extrusion preview workflow. It has not
been run. The same applies to model builds, check records and public proofs.
`src/overlays.py:write_views` accepts a SolidCraft proof build record and the
local catalog PDF to write local side and isometric SVG comparisons per size.
These projections include hidden edges and require manual review; no numerical
isometric drawing-match guarantee is claimed. Source vectors must remain local.

Version 0.1.6 requires the printed hyphen before an option: SolidCraft read `HBLFS6C` as `HBLFS6-C`, a spelling the catalog's
part number key (2019 US pp.2736 and 2778) does not print and the checker refused. The refusal names the printed code
(`HBLFS6C: did you mean HBLFS6-C?`).

Known defect: the drawn-only rib thickness of HBLFS8 and HBLFSB8 is 5.5 mm in the model, while the isometric view on p.2777 reads
4.0 to 4.6 mm (`review.toml` row 28). The recipe has to be corrected.

Version 0.1.7 cites the captured-washer screw list to p.2859, where it is printed. No part or accepted code changed.

Not made, endorsed or checked by MISUMI.

The HBLFS6 diagonal formerly used the printed 4.5 mm plate thickness as its
outer intercept. S1 vector dimension extensions locate 4.5 on the hidden plate
wall; the outer intercept is drawn-only and measured separately. See
`src/measure_outline.py` and `sources.toml`. No back-solving or band change.
