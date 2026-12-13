# HIWIN CRG guideway

Version 0.1.0 remains incomplete: block envelopes with nominal mounting bores, not usable guideway geometry.
Sources: HIWIN Linear Guideway G99TE24-2410 (2024), printed pp.173, 183–185.
The data includes eight rail sizes and 43 block variants: 15 CRGH square blocks,
13 CRGL low square blocks and 15 CRGW flange blocks. CRGL65 and super-heavy
size 15 blocks are not tabulated. Square blocks use CA/HA; flange blocks use
CC/HC. Each data row cites its own printed dimension table.

The recipe contains rectangular envelopes for every tabulated block. L, W,
H (top above the rail datum) and H1 (bottom clearance) are measured. Square blocks have six nominal bores (the printed 6-M × l pattern) at printed B/C pitches and tap depth.
Diameter, centers and B1 edge offsets are independently checked from cylinder
faces and body bounds. Each mounting axis must have no more than 0.005 mm
lateral drift over its nominal bore depth, using the same model-measurement
tolerance as the bore positions. Extra cylindrical features fail the six-bore
count; split walls and reversed cylinder directions count as one bore. Both envelope end positions and side positions are
checked against the mounting-center datum; a displaced envelope fails even
when its overall length and width are unchanged. Each tap depth is checked by a floor-to-top face-distance
probe; missing or incorrect measurements fail. CI must validate the face picks. Flange blocks have six nominal through bores: four outer holes use C and
two center-row holes use C1 (p.185). C1 is independently measured. T1 and
the flange profile remain GAPs. Missing or incorrect envelope measurements fail. No fit, mounting,
mass or drawing proof is claimed. Density is not established, so published block
masses remain GAPs; no density has been selected to match an envelope. The
checker also reports each companion rail label (WR, HR, HC, D, h, d, P, E)
and rail kg/m as explicit GAPs: no rail is present in a block insertion.
[DIMENSIONS.md](DIMENSIONS.md) lists the dimension/source coverage and codes.

Interchangeable blocks accept Z0/ZA preload and H/P accuracy with +CS. ZB and
SP/UP require matched assemblies. Special blocks, seal extensions, rails and
assemblies are refused explicitly because their geometry is not implemented.
No fillets or drawn-only values are used; no back-solving or source conflict
is claimed. Printed labels take precedence over drawing proportions.

Pending: rail and assembly recipes and grammar, flange
and seating profiles, cover-strip fixtures, independent probes for the remaining
labels, vector crops, stroke widths and two-axis scales. CI must build and
inspect the recipe. DRAWINGS is empty and no overlay agreement is claimed.

Interchangeable block configurations preserve both preload (Z0/ZA) and
accuracy (H/P) when reconstructing the ordering code (S173, printed p.173).
The four combinations share geometry; this preserves ordering identity and
does not establish the mechanical preload or accuracy of a simplified model.

The standard plastic and optional metal end jigs are not modeled. All their
printed dimensions (S186, p.186) are recorded separately in `data/end-jigs.csv`
and appear as explicit GAP rows, including the cover-strip height HC.

The independent checker reader also exposes `ordering(code)` to decode the
printed p.173 ordering fields before checking model availability. It separates
interchangeable blocks, interchangeable rails (including the p.174 variant
without a cover strip), and matched assemblies. Special block/rail markers,
block count, matched rail count in Roman numerals, preload, accuracy, and dust
protection remain distinct fields. The p.174 rail length range is 100–4000 mm;
this range alone does not establish an end distance or mounting hole count.
`parse(code)` continues to refuse rails, assemblies, special blocks, and optional
protection because their recipes are unfinished. Decoding a request does not
claim that its geometry has been built or checked.

The independent reader exposes `standard_rail_layout(ordering(code))` as a
specification helper. It retains the tabulated P pitch and E distance at both
ends (printed p.183), requiring `L = 2E + (n - 1)P`. For example, size 45 at
150 mm has centers at 22.5, 75 and 127.5 mm. This helper rejects special rails
and lengths needing nonstandard ends; it does not change the catalog ordering
decoder's 100–4000 mm range (printed p.174). It does not establish a custom-cut
end policy, generate geometry or enable rail insertion.

Malformed ordering codes report the first identifiable broken field from printed
p.173: model prefix, size, load/mounting combination, assembly count, rail
mounting, preload, accuracy or protection. Rail lengths outside 100–4000 mm
cite p.174. Diagnostics never repair a code or supply missing fields. Regression
tests cover all 43 block variants with each protection option and all matched
preload/accuracy combinations; these test decoding, not geometry insertion.

The independent `src/rail_check.py` requirements probe covers bare-rail L,
WR, HR, d, D, P, E and h from measured bounds, cylindrical walls and
shoulder-to-top distances. It rejects missing measurements and displaced
or tilted holes. HC and rail mass remain declared GAPs. This probe is tested
with synthetic measurements only; it is not connected to insertion and does
not establish that a rail has been built or checked. Rail insertion remains
refused until a recipe and actual measurement commands are available.
