# MISUMI US linear bushings

`misumi.lb.linear-bushing` 0.1.0 models standard straight single and double
sleeves, short sleeves, compact sleeves, and single round and square flanges.
Sources are the MISUMI 2019 US catalog, printed pages 374–379. The independent
catalog re-read is recorded in `review.toml`; SolidCraft geometry checks and
maintainer review remain pending. Not made, endorsed or checked by MISUMI.

## Coverage

Straight types are listed in `data/types.csv`. LMUT/SLMUT use the short
recipe, LMK/LMKW the compact recipe, LHFR/SLHFR the round flange recipe,
and LHFS/SLHFS the square flange recipe. Codes use an unpadded shaft size
and an optional L, G or H grease suffix. Material and finish variants use
their printed ordering prefixes. No length or tapping alterations are supported.

`codes.txt` selects 200 geometry samples deterministically. Offline tests
compare all printed ordering codes with the reader's table and configuration
routes. Every recipe row and ordering type is sampled, including shortest
and longest lengths. The 298 distinct type/size pairs exceed the sample cap;
full type/size coverage belongs to the offline tests.

## Checks

The independent checker reads cited catalog data, never design tables.
It measures envelopes, coaxial bores, groove roots, widths, spacing and
location, end rounds or chamfers, and flange mounting holes and pitch circles.
Printed tolerance boundaries include floating-point comparison epsilon.
Sleeve volumes are exact integrals of the simplified shapes, with relative
numerical tolerances; these are geometry consistency checks, not mass checks.

## Gaps

Balls, retainers, seals and lubrication are omitted. No density is assumed;
mass, load ratings, physical accuracy and material certification remain
explicit GAP rows. Missing native meridian seams leave end-feature measurement
GAPs. Undimensioned flange edge and corner rounds are omitted. Proof hooks
compare selected outer rims only; they do not establish full drawing matches.
Rendered previews and SolidCraft geometry checks require CI.

## Out of scope

Economy E-/C- codes and non-US codes are refused. Recognized unmodeled types
are listed with catalog citations in `src/pending.py` and
`data/out_of_scope_types.csv`. These types are absent from design choices;
the Python checker retains their informative refusal. No additional body
shapes, alterations or internal bearing components are modeled.
