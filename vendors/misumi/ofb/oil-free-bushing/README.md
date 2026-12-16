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

The MPBZU outside inlet guide uses the printed nominal D minus 0.05 to
0.03 mm diameter limits and an approximate 0.5 mm axial depth. Its diameter
is measured from the inserted part. SHBZ/SHBR use one revolved closed
section with both bore rounds, the left outside chamfer, and the right
15-degree outside guide, at the midpoints of the printed ranges. Their
end-specific tangent circles are checked independently. Other printed end treatments and guides
remain sourced GAP rows and require implementation. Graphite
patterns and surface texture are omitted.

The requested midpoint end radii cannot both fit the smallest MPBZU wall.
On p.443, the inner R0.5–1 and outer R0.2–0.3 ranges give midpoint
radii totaling 1 mm. MPBZU5-8's midpoint d F7 is 5.016 mm and D m6 is
7.0105 mm: the end-face land would be -0.00275 mm. At the printed guide
midpoint diameter 6.96 mm it would be -0.028 mm. The tangent points cross.
Using smaller radii within the printed bands can avoid this conflict;
changing the bore or barrel fit cannot be used to hide it. The static
round-clearance audit covers every MPBZU size and listed code. These
rounds remain unimplemented; this is a conflict with the midpoint policy,
not missing catalog dimensions.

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
