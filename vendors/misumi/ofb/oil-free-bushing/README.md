# Oil-free bushing draft generator

This folder contains an independently tested refusal policy for Economy codes.
It is a registered draft generator. SolidCraft insertion remains untested. Its
id is `misumi.ofb.oil-free-bushing`, with initial version `0.1.0`.

`data/refusals.csv` preserves the supplied US availability lookup. This evidence
has no dimensions. Only the two exact resolved US codes are named in refusal
messages; other standard codes must be validated against the US ordering tables.
All E-/C- prefixes are refused, including codes absent from the lookup.

The complete recipe port is outstanding. The supplied references now cover the
2019 US chapter, including page 449 for the SHBZ/SHFZ first samples. No
workbench dimensions or manufacturer CAD were used. No geometry guarantee is
made by this preparation.

The straight ordering tables are now transcribed in `data/straight-sizes.csv`:
27 MPBZ sizes (including 20A and 25A) on printed page 442 and 15 MPBZU sizes
on page 443. Each row cites its source and records bore d, outside diameter D,
wall N and every discrete length L. `src/straight.py` independently validates
these ordering combinations; it does not insert or build geometry. No arbitrary
length increments, taps or alterations are accepted. End treatments,
inlet guides and material specifications still require separate transcription
before these rows can support a complete design.

`data/bronze-sizes.csv` adds all 11 sizes each of SHBZ, SHBR and SHFZ from
printed page 449. It records discrete lengths, d, D, N, bore and outside fit
deviations, L deviations and (SHFZ only) H, t and t deviations.
`src/bronze.py` validates these ordering combinations, including SHBZ10-12 and
SHFZ30-50. SHBZ uses F7/m6; SHBR and SHFZ use E7/r6. SHFZ has different
outside diameters from the straight types at sizes 20–30. Recommended housing
and stopper screw dimensions are assembly advice, not bushing dimensions.
End treatments, guide dimensions and material behavior remain outside these
ordering checks. The bronze and straight Rhai readers validate the transcribed discrete lengths;
insertion remains untested in SolidCraft.

`data/flange-sizes.csv` records all 12 F7 sizes each of MPTZ (round), MPTSZ
(square) and MPTNZ (compact), printed page 447. The 129 ordering combinations
include only listed lengths. The table records d, D, H, T, t, d1, d2, P.C.D.,
shape-specific W/F/A, fit deviations and mounting-hole counts. Empty shape
fields mean not applicable. `src/flange.py` validates ordering membership;
round-flange recipes and checks exist; square and compact recipes and all drawing overlays remain outstanding.
G6 MPTP/MPTNP types are outside this preparatory parser. Guide and end-treatment
ranges, accessory specifications and finish labels remain outstanding.

The draft `parametric/ofb-straight` design now provides MPBZ and
MPBZU cylindrical envelopes with mid-band fits for every prepared size, with discrete-length
validation in its Rhai reader. Its tables are derived by `src/tables.py`.
`src/check.py` independently measures bore, outside diameter, length and radial
wall from inserted geometry. Guide/end-treatment and finish rows are runtime
GAP declarations, so the envelope checks cannot imply full catalog compliance.
This is still an incomplete generator:  the remaining geometries,
complete dimension transcription and drawing overlays are outstanding. No model
has been built or checked in SolidCraft.

The straight source table now records per-size lower and upper deviations for
bore F7 and outside m6 and the printed -0.3/-0.1 mm L deviations. Configuration
rows use the midpoint of each diameter interval; extrusion length is ordered L
minus 0.2 mm. Independent checks compare actual dimensions with the printed
intervals. Nominal dimensions fail these checks. N is a nominal reference wall;
its interval is propagated from the two printed diameter fits. This change does
not complete the inlet guide or end treatments and carries no mass claim.

`data/straight-end-details.csv` now records the printed end-detail labels on
pp.442–443. MPBZ has six labels: chamfer C, inlet extent and angle, and
detail A radius, angle and extent. MPBZU has three: outer and inner radii
(two places each), and inlet diameter deviation from nominal D. These are
not ordering options. The checker emits a separate sourced runtime GAP for
each omitted label at every size, rather than hiding them in one general row.
No geometry or measured value is claimed for these omitted features.

`src/flange_check.py` adds independent L, d F7 and D h7 checks from measured
bounds and concentric axial cylindrical surfaces. It rejects missing bore or
barrel measurements, including when an off-axis mounting hole is present.
The existing p.447 flange dimension columns each produce an individual runtime
GAP row until their geometry and measurement are implemented; inapplicable
shape columns produce no row. T uses its printed tolerance interval. These
preparatory checks do not complete the flange designs.

`src/bronze_check.py` independently checks L, d, D and reference wall N
against the existing p.449 fit limits for all 155 SHBZ/SHBR/SHFZ ordering
combinations. It reads actual bounds and concentric axial cylindrical surfaces;
missing measurements fail. SHFZ H is checked at its printed nominal value;
t uses an independent face-to-face measurement and missing measurements fail.
End treatments and drawing overlays remain outstanding, so
these checks do not establish full catalog compliance.

`src/ordering.py` routes all transcribed straight, bronze and F7 flange codes
through their independent ordering validators. Known types on pp.446–447 and
460–461 without prepared geometry receive an explicit valid-type refusal;
this does not validate their sizes or options. Economy refusal takes priority.
The registered Python reader uses this router and refuses page 447 square and compact geometries until their recipes exist.
The straight checker now requires concentric bore and outside cylinders as
well as the bounding envelope. Missing or off-axis cylinders cannot supply
wall thickness or pass a diameter check.

The draft `ofb-bronze-straight` recipe covers SHBZ/SHBR and
`ofb-bronze-shoulder` covers SHFZ. Each size has exactly one configuration
and reader table row. Bore, barrel diameter, length and shoulder thickness use
printed fit midpoints; H uses its printed nominal. Named barrel, shoulder and
through-bore features are SolidCraft commands. Page 449 specifies Special
Bronze Castings and requires lubrication; these types have no graphite-pattern
claim. End rounds, guides and chamfers are omitted and remain separate GAP
rows. The shoulder checker selects opposing annular faces to measure t; absent
or out-of-band measurements fail. No insertion or geometric proof is claimed.

Two draft round-flange designs, `ofb-round-2` and `ofb-round-4`, cover
all 12 MPTZ sizes on page 447. Separate topologies carry two and four mounting
holes respectively. Named SolidCraft barrel, shoulder, through-bore, clearance
and counterbore features use printed table dimensions and fit midpoints.
`src/round_check.py` independently checks those diameters, mounting centers,
hole count, flange thickness and counterbore depths. Missing measurements fail.
The face-distance hooks still require CI validation. Page 447 square and compact flange
recipes, end details, graphite distribution, accessory screws and overlays
remain outstanding; these designs do not establish catalog compliance.

Registration at version 0.1.0 connects the five prepared designs to independent
checks and CI camera views. `codes.txt` enumerates every prepared size and
length, plus Economy, unfinished type and invalid-length refusals. No Checked
status is claimed. Page 447 square and compact flange types remain explicitly refused.

US types on pp.444–445 (MPBR/MPBRU, MPBP/MPBPU, MPFZ/MPFZU),
p.448 (MPIZ/MPITZ, MPCZ/MPCTZ, MPWZ/MPWTZ), and p.450
(MPNT/MPNTW) are explicitly refused as valid types, not modeled.
This is a type inventory only; it validates no size or option. In particular,
SHTZ/SHTNZ are flanged bronze bushings, not thrust washers.

The US housing and pillow-block types on printed pages 451–459 are explicitly
refused as valid types, not modeled. This includes the listed non-contact seal
variants and the four dust-seal variants on page 452. These refusals identify
the printed type only; they do not validate a requested size or option. The
source inventory is in sources.toml (S451–S459).

SHTZ round flanged bronze bushings on printed US page 450 now use the
round-flange recipes: eight sizes (6, 8, 10, 12, 16, 20, 25, 30) and all
25 listed length combinations. Independent `data/bronze-flange-sizes.csv` records the
page-450 dimensions and fit intervals, without assuming page-447 lengths.
The reader names Special Bronze Castings and the lubrication requirement.
The checker measures the envelope, bore, barrel, flange and mounting geometry;
printed inlet extent, inlet angle and shoulder rounds remain explicit GAPs.
End treatments, overlays and native validation are still outstanding.

MPGZ standard thrust shoulders (2019 US p.446) use the existing shoulder
recipe with independent E7 bore and r6 barrel fit intervals. All 14 sizes
and their printed discrete lengths are registered. End rounds, inlet guides
and detail A remain declared GAPs. This is incomplete geometry coverage;
native insertion, overlays and public proofs still require validation.

SHTNZ compact bronze flanges (US p.450) use two dedicated recipes for the
printed two-hole and four-hole patterns. All eight sizes and 25 discrete
length combinations are registered. Parallel flats are D+6 wide; mounting
centers use the printed F and A coordinates. Independent checks measure the
width, mounting coordinates, bore, barrel, flange thickness and counterbores.
The inlet guide and root rounds remain explicit GAPs. Native validation and
per-size overlays remain outstanding.
