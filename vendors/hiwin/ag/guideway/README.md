# HIWIN AG angle guideway catalog foundation

Version 0.1.0 is registered for CI diagnosis. The recipe currently creates only
two rectangular rail envelopes. It is incomplete and has no fit guarantee.
The supplied 2024 catalog defines a matched assembly of perpendicular rails;
standalone block and rail ordering codes are not published in this chapter.

The dimension ledger transcribes all five rows of the p.210 table, including
nominal mounting thread diameter and engagement. A dash means not applicable.
The independent specification ledger emits GAPs for unavailable measurements.
No validated assembly, mass check, drawing match or fit guarantee is claimed.

Page 209 conflicts with itself for AG30 lengths 1640 and 2040 mm. The parser
refuses these against the explicit 1200 mm maximum. Standard end distances are
20 mm; custom end distances and special E variants require further dimensions.
Accessories, seals, grease nipples, end caps, internal circulation and raceways
are not modeled. No guessed density or tuned drawing dimensions are used.

The full assembly recipe, native reader validation, vector measurements and
independent model probes remain outstanding. Missing model measurements FAIL
the registered checker; they cannot make an incomplete model pass. Preview and public proofs require CI.

The p.210 merged L2 cells apply to both load types: 46.4 mm for AG25
and 58 mm for AG30. Their H-load hole patterns differ from C-load:
AG25H B/B1 = 64/7.3 mm; AG30H B/B1 = 76/8.5 mm. Reading the flattened
PDF text as independent rows loses those cell boundaries. Regression checks
cover all five patterns and the printed relation B + 2 B1 = L1.

K1 is also merged across each AG25 and AG30 C/H pair: 4.2 mm and
5.25 mm respectively. It is independent of the adjacent B1 column.
The catalog reader retains X/Y mounting types and the Roman matched-rail
count; p.203 does not state a ten-rail limit. These metadata do not imply
that either mounting type has an implemented insertion model.

Absent model inspections and unpublished masses are explicitly GAP rows,
excluded from passes. An available measurement outside its band remains a
FAIL. No zero mass or assumed material density is used as a reference value.

`src/rail.py` defines independent top-mount rail requirements: envelope,
nominal through bore, counterbore diameter/depth, hole count, every axial
center, both end distances and each pitch. These are requirements for future
SolidCraft probes, not generated geometry. Bottom-mounted rails refuse these
requirements because p.204 refers their dimensions to HG. Missing probes are
GAPs only when the inspection is absent (`None`); incomplete supplied
inspections fail each missing required probe. Rail count uses exact equality.
`src/tables.py` derives the two insertion lookup tables from the cited data;
a dedicated regression test checks their committed contents even while this
foundation remains unregistered.

`src/assembly.py` collects block-label and rail requirements for one
perpendicular rail pair. It checks the printed number of blocks per rail,
every applicable block label on every supplied block, and both top-mount
rail hole patterns. This is a probe contract only; no built-model probes are
implemented. A bottom-mount rail remains a GAP rather than using the wrong
counterbore requirements. Matched-set multiplicity is not inferred by this
pair-level contract. Tests perturb every block label for every size to check
that wrong available measurements fail.

`src/rail_measure.py` now extracts envelope, hole counts, nominal bore and
counterbore diameters, and axial/transverse hole centers from one rail body's
SolidCraft measurement and face responses. It accepts translated X/Y rails
and deduplicates split cylindrical walls. Wrong geometry and missing required
geometry fail. When model.edges are supplied, circular rim elevations measure
counterbore depth for each hole, check that the counterbore opens at the rail
top, and check that the through bore reaches the bottom and meets its
counterbore. Reconstructed circular arcs must agree with reported edge lengths;
split and reversed arcs are supported. Each rim must cover the full circle.
Angular interval unions prevent repeated or overlapping partial arcs from
hiding a missing segment. Missing or incorrect required rims fail.
When edges are not supplied, depth stays a declared GAP: infinite cylinder axes
do not measure trimmed wall extent. This adapter has only fixture validation
and is not connected to an insertion model.

The reader foundation now includes a native field-template descriptor and Rhai
resolver, plus `codes.txt` grammar examples for every size and refusals. These
are not insertion claims: the recipe is still missing and this folder remains
unregistered. The resolver preserves both mounting directions, both lengths,
preload and matched-set count; it refuses special E variants, accessory options,
noncanonical Roman counts and unsupported standard lengths. The template uses
numeric fields for lengths and block count so an E suffix reaches the explicit
special-rail refusal. A required slash separates the two axes. Local tests cover
field boundaries across all sizes, preloads and mounting combinations; native
Rhai execution and parameter round trips still require CI after a recipe exists.

`assembly.evaluate_geometry` combines raw rail inspection responses with the
block-label ledger. The caller must identify each rail explicitly; no rail is
selected by matching expected dimensions. Missing inspections and provided
inspections with missing or wrong geometry fail. Bottom-mounted rails
retain their HG-dimensions GAP. Rail measurements now report printed pitch and
both end distances explicitly in addition to absolute hole centers. This adapter
still requires a recipe and inspection-command integration before insertion can
be checked.

A supplied block inspection is a measurement claim: missing labels or missing
blocks fail their rows, including when the entire block inspection is absent.
This rule also survives raw rail inspection aggregation.

The standalone dimension ledger uses the same rule: an absent inspection
(`None`) declares measurement GAPs; a supplied dictionary must contain every
applicable label. Empty dictionaries and missing labels fail. The checker entry point requests named rail and block inspections. Missing
measurements fail; fixture tests do not establish inserted-model conformity.

Absent raw rail inspections retain the full per-dimension requirement ledger
for each axis, rather than collapsing all missing measurements into one GAP.
These rows fail until actual geometric measurements are supplied.

`src/block_measure.py` checks nominal mounting-hole cylinders on both
perpendicular block faces. The caller supplies the selected block's faces and
longitudinal axis. Diameter M, span B and the printed 2x5 (H) or 2x2 (C)
hole count are measured without selecting cylinders by expected diameter or
position. Split walls and reversed axes are supported. Unexpected cylinder
directions, missing holes, extra diameters and wrong spans fail. This adapter
has fixture validation only; it does not measure thread engagement or the
remaining block labels and is connected to the checker entry point. Native insertion validation remains outstanding.

When block `model.edges` responses are supplied, the mounting-hole adapter
also checks printed nominal depth `l` on every hole. It permutes each mounting
axis onto the circular-rim probe axis and requires two complete circular rims.
Missing rims, extra rim levels and wrong depth fail; duplicate or overlapping
partial arcs cannot establish a complete rim. This checks nominal cylindrical
hole depth, not thread engagement. Without edges, depth remains uninspected.
These probes still have fixture validation only.

Nominal block mounting inspection also checks the complete in-plane pattern:
H blocks have a three-hole row and a two-hole row separated by printed C;
C blocks have one two-hole row. Every row spans B and shares the same
longitudinal midpoint. A displaced middle hole or wrong row separation fails
even when hole count and overall span remain correct. Reversed rows and
unordered inspection faces are supported. These are fixture-tested inspection
rules, not claims about a built part or thread engagement.

Run `python3 -m vendors.hiwin.ag.guideway.src.package_audit` for the offline
package gate. It checks the stricter 12/14 reader depth estimate, including
block and map nesting, package file sizes, the 64-parameter limit, arithmetic
parameter references, configuration targets, table cell sizes and entry modules.
These checks do not validate geometry or replace native reader execution.
