# MISUMI US linear bushings

Version 0.1.0 transcribes the standard straight single and double envelope and retaining-groove dimensions from printed page 375 of the 2019 US catalog. LMU, LMUW, SLMU and SLMUW are registered with grease suffixes L/G/H. No Economy dimensions are used.

The straight recipe makes the shaft bore, the outer end rounds and, for sizes 5 and larger, two retaining grooves from the printed B, W and D1 dimensions. Sizes 3 and 4 have no retaining grooves. Compact (LMK / LMKW), short (LMUT / SLMUT), single round flange (LHFR / SLHFR) and single square flange (LHFS / SLHFS) types have their own recipes, described below. Balls, retainer and seals are not modeled, and the small relief groove on the body at the flange root (p.379) is not modeled either. The rounds at the free end of the sleeve of the round and square flange types, drawn on p.379 without a size, are not modeled. CI builds and checks every code; see [PROVENANCE.md](PROVENANCE.md) for the level. Runtime gaps expose the omitted dimensions. No mass result or drawing overlay is published.

The checker distinguishes the bore from the outside cylindrical wall and groups
split faces before measuring. Groove-root diameter has an independent cylindrical-face check. Both groove widths and the spacing between inner groove walls use independent
face-distance measurements. A fourth measurement locates the first groove from
the first end: the centered nominal layout gives `(L-B)/2-W`. This is a
derived layout consistency check, not a separately printed tolerance. End radii use
independent three-point circle measurements of native meridian seam edges at each
end, with quarter-circle chord and native arc-length checks. Missing or ambiguous
seams retain a declared GAP. Mass remains a GAP without a cited density; absent
grooves are not treated as printed zero dimensions.

Ordering codes use an unpadded shaft size and at most one grease suffix (L, G
or H). Unknown types are invalid; 237 recognized types from catalog spreads 374–403 that are not modeled are refused as valid types not yet modeled.
Length, tapping and finish alterations are refused. Grease suffixes remain
part of the inserted part number. These rules do not establish geometry
coverage for those types.

The independent checker measures the model against the printed nominal shaft diameter, untreated outside diameter, length and groove spacing, with a 0.005 mm modeling tolerance. The printed unilateral bands are not tested against the nominal model; each row's note names them. `data/tolerances.csv` records the magnitude of each negative deviation; the upper deviation is zero. Groove width and root diameter have no printed tolerance on page 375 and retain the dimensional precision check. `data/ratings.csv` transcribes dynamic/static loads and the double type static moment. These ratings are physical-testing GAPs; geometry cannot establish bearing capacity. Both tables cite S1, printed page 375. Nickel-plated types use the separate printed surface-treated outside-diameter bands.

`data/accuracy.csv` records the printed maximum eccentricity and ball-row count for every single and double size (S1, page 375). These are declared GAP rows: nominal sleeve geometry cannot establish physical bearing accuracy, and rolling elements are omitted. No synthetic measurement is substituted.

`data/materials.csv` records the cylinder and ball materials, minimum cylinder
hardness, plastic or stainless steel retainer, nitrile seals and ambient/seal temperature limits for
all seventeen modeled types (S1, page 375). Each property has an individual citation
and an independent spec row. These rows are declared GAPs: the simplified solid
cannot certify materials, hardness or operating performance. No density is
inferred from these properties.

`src/proof.py` defines a page 375 outer-rim end-view overlay for each of the
30 straight configurations. The shared schematic is scaled to each size's D;
only its complete outer circle is selected. The section crosses the center land at half the length. This comparison establishes neither the bore nor the axial dimensions,
and is not a full drawing-match claim. Seals, retainer and rolling elements
are excluded. Mass remains a declared checker GAP without a cited density.
No axial overlay or public drawing overlay is published.


The checker also compares the exact volume of the declared simplified sleeve
with SolidCraft's measured volume, to detect extra material or hidden cavities.
The expected value is the full annular sleeve minus the two groove annuli where
present and the revolved quarter-circle outer end corners; it uses only independently read catalog dimensions. The 0.002 mm³
comparison precision is a geometry consistency check, not a catalog tolerance
or a mass comparison. The recipe builds the groove-root cylinder between the two end rounds (from X=end_r to length-end_r), so the rounds are not refilled where they are deeper than the groove, and sizes 3 and 4 also get both rounds. The first end must lie at the recipe datum X=0 so that
groove probes select the intended faces. The radius remains a declared GAP
where native edges do not expose both exterior round seams. The volume check includes the
rounds and is checked offline against numerical integration for every size.


Page 375 also supplies untreated no-seal types LMU-N, LMUF-N and LMUW-N,
and stainless-retainer types LMUF, LMUWF, SLMUS and SLMUWS. Each has samples
for shaft sizes 3–30 and default/L/G/H grease. These types share the existing
single/double recipe rows; sizes 35–50 are available only for LMU and LMUW
among the untreated modeled types. The catalog states no seals for any type at sizes
3 and 4. No-seal types omit seal temperature specifications. Stainless
retainers raise the printed ambient upper limit to 110°C for LMUF/LMUWF
and 120°C for SLMUS/SLMUWS. These are physical-property GAPs, not temperature
performance established by geometry. Black chrome types are covered below.

Nickel-plated LMUM/LMUWM cover sizes 3–50; LMUMF/LMUWMF cover sizes
3–30, each with default/L/G/H grease samples (S1, page 375). The outer
cylinder remains 52100 bearing steel; balls are 440C stainless steel
equivalent. Plastic retainers use the printed Duracon M9 equivalent
designation; F types use stainless steel retainers. Finish is returned by
the recipe reader and declared as a certification GAP by the checker.
The treated outside-diameter bands apply to the same nominal geometry;
no plating thickness is invented or added to the printed diameter.

LMUR (sizes 3–30) and LMUWR (sizes 5–30) add the page 375 black chrome ordering types,
restricted by the applicability table on page 374,
with the printed treated diameter band and optional L/G/H grease. Surface
treatment certification remains a declared GAP. No coating thickness is inferred.


Offline package tests validate native manifest parameter types against the actual
code templates, configuration targets, declared parameters in cylinder diameter,
height and base expressions, reader identifier restrictions, table cell lengths,
package sizes and reader depth estimates. A mutation test confirms that an
undeclared parameter in a base coordinate is rejected. These checks do not
replace native insertion and dimension checks in CI.

The reader matches the catalog type as a choice before reading the shaft size.
This keeps two-digit sizes such as LMU13, LMU16, LMU25 and LMU35 intact;
all four sizes are printed on page 375, with the type limits in its ordering
matrix. Recognized types that are not modeled still receive that explicit
refusal. This grammar check does not certify their geometry.

The independent source inventory `data/short_sizes.csv` transcribes the seven
LMUT/SLMUT rows on printed page 374 (S2). It includes dr, D, L, R, f, (r),
eccentricity, ball rows, load ratings, mass and the three unilateral tolerance
bands. R and (r) are distinct printed labels. LMUT and SLMUT now have a separate short recipe with a circular R/f center groove,
outer end rounds and shaft bore. All seven sizes have default/L/G/H samples.
The short checker measures R and f from a concave circular meridian seam,
validating its native arc length and radial plane without expected dimensions.
Missing or ambiguous seams remain a declared GAP. Length, outside diameter,
shaft bore and end rounds are measured independently. Its limited
outer-rim overlay uses a quarter-length section, clear of the center groove.
The overlay is not published.

`data/out_of_scope_types.csv` records later chapter type tables on printed
pages 392–403, with a source and printed page per type. Long-pilot long types
and housed bushings remain outside the implemented geometry. Both readers
recognize these names and refuse them as "valid type, not modeled". This
recognition does not validate a shaft size or ordering option.
The compact and long flanged types of pp.380-381 are not on that list:
`misumi.lhrk.flanged-bushing` reads them.
The wide blocks `LHBBW`, `LHBBWF`, `SLHBBW`, `SLHBBWF`, `LHBBS` and `LHBBL` are not on that list: `misumi.lhbb.bushing-block` reads them. Sources cite the
original US PDF filenames, including the `_001` suffix where supplied.

`data/flange_single_sizes.csv` inventories the 15 standard single flange
size rows on printed page 379 (S10, spread 0378). It records dr, D, L, H,
T, d, d1, t, P.C.D., W, F and A. Empty F cells preserve printed dashes for
sizes below 16; they are not zero dimensions. Round, square and compact
outlines share this table, but their shape and hole-count rules still need
recipes and independent checks. This inventory does not establish type or
option availability. Round and square single flanges have recipes (below); the compact outline and the other flanged types are not modeled.

The independent page 379 inventory also records untreated and treated diameter
bands, the symmetric length tolerance, eccentricity and perpendicularity limits,
ball-row counts, dynamic and static load ratings, and separate round, square and
compact flange masses in grams per piece (`data/flange_single_performance.csv`).
These published physical values do not certify a nominal solid, and no density or
mass comparison is inferred from them.

Single round flange LHFR and SLHFR now have a dedicated recipe for every
shaft size on page 379 (3–50 mm), with all four grease choices sampled.
The independent checker measures H, D, dr, L, T, d, d1, t and P.C.D.; each
mounting hole must have two coaxial cylindrical walls. Physical load ratings,
accuracy, internal components and mass remain declared GAPs. Undimensioned
edge rounds are omitted. The shared end-view proof compares the flange rim
at X=0; it does not prove the axial profile or mounting-hole outlines.

Single square flanges LHFS and SLHFS use the page 379 dimensions and a separate recipe. The four mounting holes lie on the printed pitch circle at 45 degrees to the flange edges. The flange is W across its flats and its four corners are cut by the diameter H; the checker measures both. Undimensioned edge rounds are omitted; no square flange overlay is published.

Code ownership: unsuffixed `LMU<n>` and `LMUW<n>` codes are read by
`misumi.lmu.linear-bushing`, so this generator's manifest and templates claim
only the greased forms (`LMU12L`, `LMUW12G`) of those two types. Its reader
still parses the unsuffixed form for the offline tests.

Version 0.1.1: the grease suffix is one of the printed letters L, G or H (p.374). SolidCraft took any letter or digit, so
`LMUT60` was built as an LMUT6 and `LHFR12-N` as an LHFR12. A size a type is not printed in is refused with the checker's words.

Version 0.1.2 corrects three cells after a re-read of every row against the catalog pages. Single dr 13 has B = 20.4 mm, not 22
(p.375, one merged cell for dr 12 and 13), so its first groove lies 4.5 mm from the end, not 3.7. The flanged single dr 35 has
outside diameter bands of 0/-0.022 mm untreated and 0/-0.030 mm treated, not 0/-0.019 and 0/-0.025 (p.379).

Version 0.1.3 corrects the square flange (`LHFS`, `SLHFS`): its four corners are cut by the printed diameter H, as drawn on p.379.
Before, it was a plain square W x W, 2.2 to 14.1 mm too large across the diagonal. No accepted code changed.
