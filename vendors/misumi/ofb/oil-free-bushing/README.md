# MISUMI US oil-free bushings

Generator `misumi.ofb.oil-free-bushing`, version `0.1.6`, uses the cited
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
insertion and spec checks run in CI on every code in codes.txt.

The table check compares the printed nominal dimensions with the catalog PDFs and reports no findings.
It does not cover the length lists or the fit deviations. The length lists were compared with the PDF text of
pages 442, 443, 446, 447, 449 and 450, and with the availability grids on pages 446, 449 and 450, and agree.

## Gaps

Each recipe revolves one closed half-section that contains the printed end
details: detail A (a 10-degree cone blended into the end face), bore and outside
rounds, chamfers, root fillets and the 15-degree inlet guide. Flange flats and
mounting holes are cut afterwards.

Printed ranges are modeled at their middle value. Where the wall is too thin for
that, the size table records a smaller value inside the range, in 0.05 mm steps,
that leaves a flat end face of at least 0.2 mm. The checker accepts the whole
printed range, measures every detail from the part's exact edges, and fails when a
modeled detail is missing.

SHFZ's flange is printed 2-C0.3 to 0.5 but drawn with only its front rim beveled;
the printed count wins, so both rims are beveled.
The MPBZU guide diameter is printed (D - 0.05 to D - 0.03), its length is not: the
0.5 mm depth is approximate.
The small undercut between flange back and barrel on the MPT and SHT types has no
printed size and is not modeled. The hexagon socket low head cap screws that the catalog lists as accessories of the MPT and SHT types are not modeled.
Graphite, surface texture and surface finish are
not modeled.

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
`src/ordering.py`.

## Independent catalog review

An independent AI read compared the data rows with the cited pages. Two of its readings were wrong and were
corrected from the PDF text and rendered crops: MPBZ100-120 is not printed (p.442 lists 80 and 100; 120 is the
outer diameter), and SHTNZ8-25, SHTNZ25-60 and SHTNZ30-70 do have availability dots on p.450. That grid heads its
last two columns L60; the last is read as L70, the length the main table prints for size 30.
The Economy availability lookup has no catalog page and remains unverified. This review does not establish
Reviewed status.

Version 0.1.1 corrects refusal texts and a source note; no accepted code changes. A size or length the catalog does not list is refused with the type,
the size, the printed lengths and the page (`MPTP6: L must be one of ... mm (2019 US p.447)`), in the same words from SolidCraft and
the checker. The source note for p.446 no longer names
MPSZ end-detail rows or checks, which do not exist, and no longer calls the measured MPGZ and MPKZ end details gaps.

Version 0.1.2: a code that lacks one hyphen is refused with the code it stands for (`MPTZ1020: did you mean MPTZ10-20?`), in the same
words from SolidCraft and the checker. No accepted code changed.

Version 0.1.4 leaves the `end_outer_r` cell of the SHFZ and MPGZ rows empty: their pages (p.449, p.446) print no outer end
radius, and no part ever used the number. No part or accepted code changed.

Version 0.1.6 changes the check only: on the compact flanges with four holes it took the flange thickness at a point inside a counterbore,
which SolidCraft 0.77.0 measures to the counterbore floor. It now takes a point on the bare face. No part or accepted code changed.
