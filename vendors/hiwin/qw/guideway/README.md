# HIWIN QW catalog foundation

This is an **incomplete, registered generator** with a top-mounted rail recipe.
Blocks and assemblies have no recipe yet. No geometry or proof has been validated. It must not be
published as Checked. The intended generator id is `hiwin.qw.guideway`, version
0.1.0.

The source is HIWIN Linear Guideway G99TE24-2410 (2024), chapter 2-7.
`data/dimensions.csv` transcribes every dimensional column and both mass columns
for QWH17/21/27/35CA (printed p.129) and QWW17/21/27/35CC (printed p.130).
`data/rails.csv` records p.128 length rules. Each row cites its source and printed
page. A dash is retained as not applicable, never converted to zero.

`src/catalogue.py` independently recognizes p.120 block, rail and matched assembly
codes, including special requests and options. Recognition does not promise
geometry for special requests. Equal-end-distance non-standard rails use Eq.2.3
with positive E no greater than P/2; a particular custom E needs manufacturer
confirmation. No rail is joined beyond the printed 4000 mm maximum.

The rail recipe uses printed envelope dimensions and two counterbored hole rows.
Configurations suppress unused holes for the selected length. Raceway relief
is not modeled. Outstanding work includes block and assembly recipes/readers,
remaining measured check rows, validated proof overlays and CI builds.
Mass checks require a declared GAP until density and the material composition of
the assembled block are supported by an authoritative source. No density is
inferred from a bounding box. No drawn-only dimension has been invented or
back-solved.

Additional catalog tables now cover lubrication drilling and o-ring limits
(p.124), seal and scraper thicknesses (p.125), nominal and maximum protection
lengths (p.126), and installation shoulder/fillet limits (p.127). Installation
limits describe the mating support; they are not radii to add to the part.
`Part.protection` exposes the selected protection's printed lengths, including
maximum screw/lip projection, independently of the base block length.

`src/check.py` implements rail envelope and coaxial hole-pattern measurements
from actual body bounds and cylindrical faces. Block bounds are measured in the assembly datum: W and L as extents,
H and H1 as elevations from the rail base. Nominal mounting diameters and the B/B1/C pattern are measured from cylindrical
faces, with each row and column checked separately. Remaining block labels,
including blind thread depth and mass, are explicit GAPs with their citations.
Assembly measurement is still refused. It does not yet check the rail section
and is not a complete spec check. Rail counterbore h is measured from top and
annular-floor face probes at every mounting position; a missing distance fails,
and an evaluator call without depth measurements reports GAP. Rail mass is an
explicit GAP with no measured value because no cited density is established. Tests use
synthetic measurements solely to verify that missing or wrong geometry fails;
these are not evidence that a QW model has been built.

The rail mounting pattern has two rows separated by printed WB, not a single
centerline row (p.128: 2 x n holes; p.129 end view). Each row has the p.128
pitch and equal end distances. The checker tests every through bore and its
coaxial counterbore at the measured X/Y position, and measures WB, P and both
end distances directly from those positions. Synthetic tests reject the old
centerline pattern, missing bores and displaced counterbores for all four sizes.

Mounting hole counts are transcribed separately in `data/block-patterns.csv`:
QWH17/21CA and QWW17CC have four; QWH27/35CA and QWW21/27/35CC have six
(pp.129–130). All blocks have two longitudinal rows. Six-hole blocks have three transverse
columns: C spans the two rows, and B and B1 are checked on both rows. The middle
column's transverse ordinate is drawn-only and remains a declared GAP pending
vector measurement; it is not inferred as half B. Nominal diameter is checked on every hole.

For ZZ/DD/KK blocks the envelope check uses the selected nominal protection
length from p.126, rather than the standard SS length L from pp.129–130.
The base length L remains an explicit GAP because the protected envelope does
not measure it independently. Tests reject an unchanged SS envelope for each
option on all eight models. Maximum projection lengths, seal thicknesses and
protection geometry remain unmeasured; this correction does not validate them.

Accessory dimensions from pp.124–126 now have explicit GAP rows in every
applicable block check: o-ring diameter and width (with the printed width
tolerance), maximum lubrication drilling depth, seal and scraper thickness,
and the selected protection's maximum projection length. These rows carry
no measured value or pass credit. Size 17 has no p.124 lubrication row;
no value is extrapolated from another size. Installation support dimensions
on p.127 remain reference data, not measurements of the inserted part.

Corresponding mounting holes are checked for both row and column alignment.
Shifting one whole column preserves B, B1 and C but fails this topology check.
The mounting pattern's longitudinal location relative to the block ends remains
an explicit drawn-only GAP: printed C establishes spacing, not the end offset.
No symmetry-derived offset is presented as a printed dimension.

The checker now refuses special-request E parts, bottom-mounted T rails, RC
reinforced caps and matched multi-rail axis sets before requesting measurements.
The p.120 parser still recognizes these catalog codes; recognition alone does
not verify their geometry. Direct evaluator calls enforce the same restriction.
Standard rails also require the assembly datum: X center at zero and base Z
at zero. A translated rail can retain WR, HR and length while breaking the
block's assembly datum, so extent checks alone are insufficient.

`evaluate_assembly` accepts separately identified component measurements and
runs the existing rail/block checks for each component. It checks the requested
block count and printed N on both sides using actual rail and block bounds,
so lateral displacement fails even when each component width is correct.
Missing bounds fail; remaining feature and mass GAPs retain no pass credit.
This evaluator is not wired to `check`: recipe body identities and insertion
are still missing, and assembly measurement through that entry point remains
refused. Synthetic component fixtures do not establish built-model fit.

`src/tables.py` now compiles the design tables under
`parametric/qw-guideway/tables/` directly from cited data. The block table
contains all eight models; the rail table reconciles both dimension tables
and the independent length rules before sharing a rail row across block types.
Accessory tables preserve their individual citations. Missing or duplicate
labels, missing citations and conflicting rail dimensions stop compilation.
`NONE` means a field is absent from that model's printed table; the printed
K1 dash remains a dash. In particular, flange M specifies diameter without a
thread depth; square Mxl supplies both. No absent depth is invented.
These tables are preparatory: no recipe or reader consumes them yet, and all
rows remain `needs_review`. Global `tools/tables --check` discovers registered
generators only; the offline QW tests check these unregistered tables directly.

A second design, `qw-block`, now consumes the cited block and rail tables for
all eight standard interchangeable block envelopes. H/H1 retain the assembly
rail-base datum, W and L set the envelope, and a rectangular rail clearance is
explicitly appearance, approximate. It contains no mounting holes or flange
steps yet; these remain unfinished printed features, not guaranteed geometry.
The checker queries the named Block body. The earlier statement that no recipe
consumes the tables is superseded by the rail and block recipes. Assemblies and
public drawing comparisons still await implementation and CI validation.
