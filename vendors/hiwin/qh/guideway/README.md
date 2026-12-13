# HIWIN QH catalog evidence

This directory is incomplete preparation for `hiwin.qh.guideway` version 0.1.0.
Its root manifest registers the checker and catalog evidence for CI discovery.
It is not Checked or ready for publication; block and assembly insertion is absent.

The only source is HIWIN Linear Guideway G99TE24-2410 (2024), printed
pages 94–95, 99–100, 102 and 103–106. Printed page numbers are used throughout; the full
catalog's one-based PDF page number is printed page + 3.

`data/blocks.csv` expands the merged dimension-table cells for all 44 listed
block variants. `data/rails.csv` records the six shared rail sections from
page 103. `nominal_hole` records the nominal thread diameter for A/C mounting
or the printed clearance diameter for B mounting; `thread_depth` is populated
only where the table explicitly prints M×l. `NONE` means absent, not zero.
Mass columns use kg and kg/m, respectively. Other dimension columns use mm.

`src/catalogue.py` decodes ordering fields independently of future design
tables. It retains special-part and accessory requests; it does not certify
that a rail has a valid end-cut pattern or that requested geometry is supported.
It checks the printed 100–4000 mm range (p.95 table 2-5-3).
It must not be used as the insertion reader without those additional checks.

Not guaranteed: all geometry, drawn-only raceways and rounds, size-specific rail length
availability and end-distance rules, accessory geometry and lengths, mass
validation, accuracy and preload performance. No density is assumed. Printed
block and rail masses remain unverified GAPs, not passes. No drawing scales
or vector measurements have yet been established. No geometry has been
back-solved or tuned. No manufacturer CAD or imagery was used or included.

Not made, endorsed or checked by HIWIN.

Additional transcriptions: `lubrication.csv` (p.99 table 2-5-14),
`seals.csv` (p.100 tables 2-5-15/16), `accessory-lengths.csv` (p.100
table 2-5-17, including the parenthesised maximum lengths) and
`installation.csv` (p.102 table 2-5-21). Installation fillet values are
maximum radii for the mating mounting surfaces, not rail or block rounds.
O-ring tolerances and maximum piercing depths do not define a standard
block's top lubrication hole. These data are not geometric checks.

`codes.txt` exercises every block row and every rail size in the Python
decoder, plus the three printed p.94 examples and refused combinations.
The printed assembly accessory syntax `+KK/E2+RC` is retained verbatim;
RC is a separate option group, not a slash-separated block accessory.
Pages 89–90 of the supplied reference set belong to MG; QH starts on p.91.

`src/check.py` now supplies independent spec rows for every populated numeric
cell of the block and rail tables. It reads only catalog data. Rail width,
height, bore diameters, pitch, end distances and ordered length are measured
from a single closed body's bounds and deduplicated cylindrical faces. The
rail runs along X, width along Y and its mounting datum is Z=0. The checker
requires coaxial bores/counterbores and rejects uneven pitches. Counterbore
depth is measured from full circular boundary rings at the bottom, shoulder
and top of every station, never from arbitrary cylinder origins. Missing rims,
unequal depths and extra levels leave depth unavailable. Split arcs must cover
each circular rim exactly once, with matching measured lengths. The 0.005 mm numerical
comparison allowance is a geometry residual, not a manufacturing tolerance.

Detached single-body block length L and width W are measured from its
bounds. H is an assembly datum height, so a detached block thickness cannot
certify it. Block mounting pitches B/C, nominal hole diameter and transverse offset B1
are also measured from four vertical mounting axes forming a rectangle. Split
walls are deduplicated; missing holes and malformed rectangles cannot certify
the pattern. An asymmetric pattern cannot certify B1. Nominal blind mounting depth is measured only when all four holes have full
circular rims at the top and at equal blind bottoms. Through holes, missing
or duplicate rims and incomplete arcs cannot certify thread_depth. This measures
the nominal hole depth, not helical thread detail; cylinder origins supply
no depth datum. Assembly bounds independently establish each block L/W/H/H1/N and rail
WR/HR/length when the rail datum is unambiguous. Blocks with intersecting
longitudinal intervals cannot supply assembly observations; touching end faces
are allowed. This checks component placement, not raceway clearance. Remaining block dimensions
and assembly holes remain unimplemented: their rows fail rather than
borrowing expected dimensions.
Mass rows are explicit GAPs with no numeric observation: the supplied QH
chapter states no density. This spec inventory does not make the generator
insertable or Checked. Tests use synthetic measurement replies only; no
SolidCraft geometry has been built or checked.

## Staged rail design

`parametric/qh-rail` now contains a SolidCraft recipe and Rhai reader for a
rail dimensional blank in every listed size. The blank includes the printed
WR/HR envelope and nominal d/D/h bores at pitch P and symmetric end distance E.
It has **no raceways** and is not a functional guideway. It is registered for CI discovery with explicit limitations in the root manifest. `src/rail.py` supplies the independent, narrower acceptance
boundary; `src/catalogue.py` remains the full catalog grammar decoder.

Only standard HGR top-mounted rails, accuracy C/H/P metadata, and lengths
L = 2E + nP within 100–4000 mm are supported by this staged reader. Other
end-cut patterns are refused as unimplemented, not claimed to be unsold.
The recipe reserves 67 bore/counterbore pairs and suppresses stations beyond
the ordered rail. No fillets are modeled: installation radius limits in
p.102 constrain the mating surfaces. `src/tables.py` deterministically derives
the package table from the cited rail data. Recipe execution, suppression
behavior and actual SolidCraft measurement still require CI validation.

Rail hole axes must be parallel to Z within a transverse direction residual
of 1e-6. This is a numerical geometry condition, not a catalog angular
tolerance. Hole diameters retain their measured precision; no rounding is
performed before comparison. Counterbores crossing the rail ends cannot
certify the station pattern. These observations still require CI execution
against real inserted geometry.
