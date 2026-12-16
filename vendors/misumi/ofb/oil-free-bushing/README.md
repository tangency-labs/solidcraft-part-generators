# MISUMI US oil-free bushings

Generator `misumi.ofb.oil-free-bushing`, version `0.1.0`, uses the cited
2019 MISUMI US catalog tables, without manufacturer CAD.

## Coverage

Straight MPBZ/MPBZU, bronze SHBZ/SHBR, shoulder SHFZ/MPGZ, round flange
MPKZ/MPTZ/MPTP/SHTZ, compact flange MPTNZ/MPTNP/SHTNZ, and square MPTSZ
use eight SolidCraft designs. Every printed size and discrete length is
validated in Python; codes.txt selects representative geometry checks.
Fits use the midpoint of printed limits. No unlisted alterations are accepted.

## Checks

Independent Python checks read catalog data separately from design tables.
They measure bore, barrel, length, flange thickness, flats, and mounting
holes and recesses where applicable. Missing measurements fail. Geometry
insertion and spec checks run in CI; no Checked or Reviewed status is claimed.

## Gaps

Straight MPBZ/MPBZU and shoulder SHFZ/MPGZ use closed revolved sections.
Printed detail A combines its slope and radius in one tangent profile.
Ranges use midpoints; when these overlap, the size table records a smaller
radius inside the printed range, in 0.05 mm steps, that leaves a flat end face of at least 0.2 mm.
MPBZU sizes 5–10 need smaller bore rounds. Bore and outside fits stay unchanged.
End measurements use exact model edges; a missing modeled detail fails.
SHFZ's flange is printed 2-C0.3 to 0.5 but drawn with only its front rim beveled;
the printed count wins, so both rims are beveled.
The MPBZU guide depth remains approximate at 0.5 mm because no size is printed.
Surface finish remains a GAP: manufacturing finish is not measured geometry.
MPKZ currently belongs to the round flange recipes and awaits integration there.
Other flange end details remain GAP rows. Graphite and surface texture are omitted.

No mass or density is assumed.
Front drawing hooks use catalog artwork with disclosed schematic proportions;
they do not establish a drawing match or verify axial end details.
Bronze types on pages 449–450 require lubrication.

## Out of scope

All other known US types, including MPSZ countersunk bushings, washers and
housings, are refused as valid types not modeled. Sizes and options for
those types are not validated. E-/C- codes are refused as unavailable in
the US catalog. Refusals name standard counterparts only where the cited
availability lookup provides them. The complete refused-type list is in
LANE-NOTES.md. Public proofs and preview require maintainer review.

## Independent catalog review

The page 450 SHTNZ availability grid omits length 25 for size 8,
length 60 for size 25, and length 70 for size 30, although the main
table includes them. The reader and checker refuse SHTNZ8-25, SHTNZ25-60 and SHTNZ30-70
as not_modelled because the catalog contradicts itself. Printed values
remain in data/ with the conflict recorded in sources.toml.
The Economy availability lookup has no supplied page evidence and remains
unverified. This review does not establish Reviewed status.
