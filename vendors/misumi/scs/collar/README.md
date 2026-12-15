# MISUMI US shaft collar migration audit

Version 0.1.0 registers six draft recipe designs: slit standard (p.332),
split standard (p.334), and two- and three-hole counterbored mounting collars (p.337), and two-hole through mounting collars (p.338).
CI geometry validation is pending; no Checked status is claimed.
The checker measures the envelope, bore and identifiable cylinder patterns independently; pending probes and
omitted manufacturing features appear as explicit GAP rows.

`data/migration.csv` records the supplied exact-code lookup results. Its product
URLs establish ordering-code resolution only. They do not supply dimensions or
establish that an Economy Series part and a US standard part are interchangeable.
`src/migration.py` preserves the mandatory Economy Series refusal and names the
US standard code only when the lookup found one.

The dimensional sources to use are the 2019 US catalog pages in `sources.toml`.
No Economy Series dimensions, builder, screenshots or check results were copied.
See the root `LANE-NOTES.md` for the unresolved source conflict and remaining work.

The page 332 transcription now records all 45 printed size rows in
`data/slit-standard.csv`, including unavailable D60, D80 and D100 rows (empty
`types`). Availability is separate from dimensions. A slash retains a printed
parenthesized alternative; it does not select a material. A colon retains the
printed Z interval; `NONE` means the table prints a dash, not zero. Interpretation
of the parenthesized alternatives remains unresolved, so these are audit data,
not model configurations. `slit-standard-common.csv` records the labeled
geometric tolerances, chamfers and dimensional relationships. Surface roughness
is a manufacturing requirement, not a geometric measurement.

The page 334 audit records all 44 split-standard size/width rows in
`data/split-standard.csv`. The common drawing labels and type/material table
are recorded separately with the same source. `src/catalog.py` selects those
printed rows and rejects unavailable combinations; it is an audit helper, not
an insertable code reader. In particular, clear-anodized SCNPAW5-8 is unavailable
even though uncoated SCNPA5-8 is listed. Every available combination can be
enumerated with `split_samples()` for eventual reader parity tests.

The page 337 audit records 27 counterbored size/width rows, all fourteen
printed dimensional columns, common drawing labels, and the six material/type
combinations. `counterbored_selection()` selects unambiguous availability dots;
`counterbored_samples()` enumerates them. SSCSG12-15 is refused because the
availability table prints a percent sign. Dimension-table asterisks and
availability-table asterisks disagree in several rows; no general star-based
availability rule is inferred. These are source audit helpers, not model support.

The page 338 audit adds 52 dimensional rows for two through-hole and two
coarse-tapped variants. `through_selection()` and `through_samples()` audit
unambiguous ordering combinations. All D18 combinations remain refused: the
shared D18/D20 availability cells and starred widths conflict with the D18
`tapped only` footnote. M is the clamp screw; M1 is the independent mounting
thread. No aluminum equivalence is inferred from a product URL.

The p.343 urethane audit includes standard and compact dimensional tables,
material and accessory tables, common labels, and ordering-code selection.
Standard codes omit width; compact codes require their printed width suffix.
Standard D12 remains a source conflict: D1 is 35 in the main table and 40 in
the size-comparison table. Its codes are refused pending clarification.
These audit tables do not provide an insertable collar design.

The p.347 bearing-fixing audit adds 50 size/shoulder rows, common drawing
labels and all ten material/finish types. The ordering suffix is shoulder
diameter Ds; short and long shoulder types use widths B and B1 respectively.
`shoulder_selection()` and `shoulder_samples()` audit steel and stainless
availability. All aluminum combinations remain refused with CONFLICT: the
type note permits only starred Ds while the footnote excludes starred Ds.
The original dots and stars remain in the data; no rule has been chosen to
resolve that contradiction. Steel and stainless model support is registered below; aluminum remains refused.

The registered `parametric/scs-slit/` draft now contains a named-feature
SolidCraft recipe and Rhai reader for 38 unambiguous p.332 size rows (162
available ordering combinations). It cuts the shaft bore, clamping slit,
clearance hole and screw-head seat from a cylindrical blank. Z uses the lower
end of the printed interval, without changing the source interval. The four
rows with parenthesized alternatives are refused pending interpretation.
`src/tables.py` reproduces its availability table; `slit_selection()` selects
source rows independently of the design. Recipe and source parity have offline
tests, but no geometry has been built or measured.

This remains an incomplete draft: clamp threads, chamfers, remaining runtime
measurement probes, drawing overlays and material/finish properties are outstanding.
Root registration enables CI discovery but does not establish Checked status. In particular,
the draft reader now routes E-/C- codes to the mandatory Economy Series
refusal before parsing US sizes, using a reproducible migration table. This
needs CI execution in SolidCraft.

`src/check.py` now provides independent p.332 bounds and an observation
evaluator for the slit draft. It preserves printed tolerances and the Z
interval, and declares omitted threads, chamfers and perpendicularity as GAP.
Missing observations are declared GAPs and never counted as passes. In particular, nominal D
fails the printed positive bore deviations. The draft bore cut now uses D plus
the midpoint of the printed +0.01/+0.05 deviations (D+0.03 mm), preserving
nominal D in the configuration and ordering code. The two deviations are named
recipe parameters citing US332; no source dimension was adjusted.
The runtime adapter also measures clamp d, R, X, axial position and head-seat
diameter from coaxial cylinder surfaces. Counterbored mounting d1 and d2 are
checked separately on each side, together with center spacing P. Cylinder-axis
origins cannot measure Y or seat depth t; these remain GAPs. No inserted geometry
has been verified.

The p.334 split and p.337 counterbored source requirements are available through
`mounting_requirements()` and `evaluate_mounting()`. They retain printed bore
and envelope tolerances, Z intervals, B/2 screw position, 2R counterbore diameter
and P/2 third-hole offset for three-hole variants. Every absent observation
is a declared GAP; measured values outside printed bounds still fail. Clamp threads and edge chamfers are declared
GAPs pending recipes and measurement adapters. These helpers cannot establish
Checked status or geometry support.

The registered `parametric/scs-split` draft covers the 44 p.334 standard
split sizes (161 available type/size combinations). It uses named blank,
bore, paired clearance/head-seat features and a full separating cut. The
bore uses the midpoint of the printed positive deviations. Threads and
chamfers are absent; material properties, drawing overlays and inserted
geometry validation remain outstanding. Configuration status is needs_review.

The registered `parametric/scs-counterbored` draft covers the 27 p.337
size rows for the two-hole SCSG/PSCSG/SSCSG family. Named axial through holes
and counterbores use P, d1, d2 and t; the slit/clamp dimensions use the same
page's independent table. This reader refuses GT types; the separate
`parametric/scs-three` reader accepts their 16 listed size rows. Its third
through hole and counterbore use P/2, d1, d2 and t. The slit is on the
side opposite the clamp screw, as drawn on p.337. Clamp threads and chamfers are still absent; no inserted geometry,
material property or drawing-overlay pass is claimed.


The registered `parametric/scs-through` draft covers 46 unambiguous p.338
size rows and 138 SCSM/PSCSM/SSCSM ordering combinations. Named through cuts
use the printed S and P; the bore, clamp and slit use the same page's table.
D18 remains a source-conflict refusal. Tapped SCSW variants remain valid types
not modeled; no plain cylinder is substituted for a thread. The checker
measures mounting S separately on each side and P between their axes. Missing
features and measurements remain GAPs. Printed threads, chamfers, manufacturing
properties, overlays and CI geometry validation remain outstanding.

The registered `parametric/scs-shoulder` draft adds 100 short/long shoulder
configurations and 280 steel/stainless ordering combinations from p.347.
Named body and bearing-shoulder cylinders use b, B/B1 and Ds; the shoulder
and bore use midpoints of their printed deviations. The clamp axis is at b/2.
Aluminum shoulder types remain CONFLICT refusals. The checker independently
observes bore and shoulder diameters from three distinct coaxial cylinders;
ambiguous surfaces remain GAPs. Threads, chamfers, bounded-face measurements,
per-size overlays and CI geometry validation remain outstanding.

`data/slit-not-modeled.csv` explicitly lists the 24 valid ordering combinations
from the four parenthesized p.332 rows excluded from the draft. The slit reader
returns their stated reason from a reproducible exclusion table. These codes
are absent from the valid sample list; no catalog dimension is inferred.
Offline sample coverage checks every valid code against exactly one reader
availability row and recipe configuration. SolidCraft CI execution is still
required, including the refusals reported in the supplied CI feedback.

The printed X = 8 (7) cell spans D8/B8 and D8/B10. Both widths retain
the alternative and are excluded until material applicability is resolved.

The slit proof hook now supplies a p.332 front-view overlay for every supported
slit ordering combination, scaled to that row's printed D1. The crop's outline
stroke is 0.577 pt, confirmed from the supplied PDF vectors. The section is the
existing Z=0 end face. The common schematic uses D1 on both axes: it does not
provide two independent printed calibration dimensions, and cannot establish
every size's bore ratio. Proof notes retain this calibration GAP, the x/y scale
ratio and half-stroke uncertainty. No drawn-only dimensions are inferred or
back-solved. These overlays are diagnostic pending CI and visual review; other
families' overlays, public proofs and screenshots remain outstanding.

The split proof hook supplies p.334 front-view overlays for all 161 supported
split ordering combinations. Its crop contains 12 outline paths (20 segments)
at 0.569 pt. The existing Z=0 end face uses the same axes as the drawing.
For SCSP10-10 the isotropic scale is 1.739993 pt/mm, the x/y scale ratio is
1.000889, and half-stroke uncertainty is 0.163506 mm. Each size is scaled to
its own printed D1; independent two-dimension calibration remains a GAP.
No drawn-only value is inferred or tuned. Public proofs and visual review
remain pending; the overlay does not establish a drawing match.
