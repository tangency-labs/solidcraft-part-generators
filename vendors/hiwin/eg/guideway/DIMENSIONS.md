# EG dimension register

Source S15 is the HIWIN Linear Guideway catalog G99TE24-2410 (2024),
chapter 2-2. Page numbers here are printed numbers (PDF page = printed + 3).
Values for every size, 15/20/25/30/35, remain in the cited data rows;
this register does not supply replacement values.

| Printed dimensions | Independent spec rows | Source and size rows |
| --- | --- | --- |
| Rail WR, HR | WR, HR | pp.57–59, rail dimensions; data/rails.csv |
| Rail D, d | Each mounting diameter and count | pp.57–59; data/rails.csv |
| Rail h | Each counterbore face distance | pp.57–59; data/rails.csv |
| Rail P, E, length | Each pitch interval, both ends, rail length | p.56 Table 2-2-22, Eq.2.2; data/rails.csv, data/params.csv |
| Block H, H1, W | Block envelope and rail-base distances | p.57 table (1) EGH, p.58 table (2) EGW-A, p.59 table (3) EGW-B; data/egh.csv, data/egw.csv |
| Block N | Both block edges to measured rail edges; standalone block GAP | Same block tables |
| Block B, B1 | Mounting axis spacing and both edge offsets | Same block tables |
| Block C | Long-load mounting axis spacing; short-load table prints no C | Same block tables |
| Block L1, L | Steel and cap spans, also anchored to measured mounting axes | Same block tables |
| Block K1 | Top-view port axis to outer mounting axis, both ends | Same block tables |
| Block K2, H3 | Side-view port axes to steel end and top, both ends | Same block tables |
| Block G, H2 | Fitting envelope to cap end and steel top | Same block tables |
| EGH M×l | Nominal mounting diameter and every blind-hole depth l | p.57 table (1); data/egh.csv |
| EGW-A M, T1 | Nominal mounting diameter and every thread depth, from the top face through the flange to T1 | p.58 table (2) and drawing; data/egw.csv |
| EGW-B clearance diameter | Every through mounting diameter | p.59 table (3); data/egw.csv |
| EGH T | Declared GAP: profile feature omitted | p.57 table (1); data/egh.csv |
| EGW T | Declared GAP: side-face ledge omitted | pp.58–59 tables (2)–(3); data/egw.csv |
| Block kg, rail kg/m | Declared GAP: no supported density/complete material volume | Weight columns pp.57–59; data/masses.csv |

End-cap port axes establish printed positioning datums. Port diameters and
depths, fitting cross-sections and attachment shapes are appearance, approximate. Raceway,
flange outline, recirculation voids and undimensioned accessories remain
omitted. An independent spec row is not evidence of a passing insertion.

The offline dimension-coverage regression checks both blocks of a two-block
assembly for all 30 size/load/mount combinations, and all five rail sizes.
With kernel geometry absent, every implemented dimension must fail and each
listed omission must retain its GAP status. Actual insertion and public
proof results must come from CI.

DRAWING-SCALES.md records the measured scale ratio and conservative two-axis
half-stroke uncertainty for all 35 default size/view combinations (rail ends and block front sections). Reproduce
it with `python3 -m vendors.hiwin.eg.guideway.src.drawing_audit <pages>` using
the supplied single-page source PDFs. This audits the schematic registrations;
it does not supply missing drawn-only profile features or insertion evidence.

FRONT-WALLS.md records drawn-only straight outer wall endpoint widths for
EGW-A at all five sizes (S15 printed p.58, source dimension 1216), with
independent W and H−H1 scales and two-endpoint stroke uncertainty. Reproduce
with `python3 -m vendors.hiwin.eg.guideway.src.front_audit <pages>`. These
are evidence for subsequent profile work; the recipe now consumes the widths and endpoint heights.

FRONT-WALLS-B.md independently records the corresponding EGW-B readings
from printed p.59 (source dimension 1217). Reproduce with the same command
and `--mount B`. These use the B artwork, not the A measurements, and
retain separate two-axis scale ratios and endpoint uncertainty. Neither
report establishes the flange underside or replaces printed T/T1.

The EGH steel profile now consumes the two-axis top corner measurements in
data/egh_corners.csv (source dimension 1218, printed p.57). Separate internal
_H configurations select that profile while retaining the rectangular EGW
profile. Both corners use the measured run and drop without back-solving;
these are not printed dimension checks. End caps remain approximate.

The EGH steel profile also consumes independently selected bottom corner lines
from printed p.57 (source dimension 1219), in data/egh_bottom_corners.csv.
BOTTOM-CORNERS-H.md records both sides and both axis uncertainties. The bottom
measurements agree with the top measurements, but were selected separately;
they are not inferred from symmetry. Positive drop in this table means rise
from the bottom face. The recipe retains independent top/bottom parameters.

EGW15 H2 is 5.5 mm in both p.58 table (2) and p.59 table (3), the same
as EGH15 H2 on p.57 (source dimension 1220; an earlier reading of 7.5 mm
was wrong, and tools/table-check now compares these cells). The independent H2 row
checks the fitting axis against the measured steel top face.

EGW T1 now has an independent kernel face-distance row for every inserted
block (pp.58-59). The steel profile consumes the measured slopes and heights
in data/egw_walls.csv, independently for A/B artwork. T1 locates the horizontal
flange underside. Unmeasured corner curves are replaced by vertical connectors
(appearance, approximate); no drawn endpoint is adjusted to meet T1.
