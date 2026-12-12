# Oil-free bushing port preparation

This folder contains an independently tested refusal policy for Economy codes.
It is not a registered generator and cannot insert a part. The intended generator
id is `misumi.ofb.oil-free-bushing`, with initial version `0.1.0`.

`data/refusals.csv` preserves the supplied US availability lookup. This evidence
has no dimensions. Only the two exact resolved US codes are named in refusal
messages; other standard codes must be validated against the US ordering tables.
All E-/C- prefixes are refused, including codes absent from the lookup.

The complete recipe port is outstanding. Missing US chapter spreads prevent
re-sourcing the required SHBZ/SHFZ samples; the available spreads cover only
442–443, 446–447 and 460–461. No workbench dimensions or manufacturer CAD were
used. No geometry, fit, finish or tolerance guarantee is made by this preparation.

The straight ordering tables are now transcribed in `data/straight-sizes.csv`:
27 MPBZ sizes (including 20A and 25A) on printed page 442 and 15 MPBZU sizes
on page 443. Each row cites its source and records bore d, outside diameter D,
wall N and every discrete length L. `src/straight.py` independently validates
these ordering combinations; it does not insert or build geometry. No arbitrary
length increments, taps or alterations are accepted. Tolerances, end treatments,
inlet guides and material specifications still require separate transcription
before these rows can support a complete design.
