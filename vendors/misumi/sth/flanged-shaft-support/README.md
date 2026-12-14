# MISUMI US flanged shaft supports

Version 0.1.0 is an incomplete port: round standard, long and thick sleeves on
2019 US pp.294 and 296 have recipes. Nine steel/stainless types and two aluminum finishes and all 19 standard
size designations are registered; long sleeves accept only 12, 16, 20, 25, 30.
Aluminum excludes 3–5, 8M and 10M; black anodize also excludes 13, 18, 30
and 50 (p.294 Available Types table). Bores are H7, replacing the Economy reference's H8. No Economy dimensions or
old check results were reused. E-/C-prefixed codes are refused; known US
standard equivalents are named without silently substituting them.

Set-screw taps are omitted. Their printed thread diameter and active axial
positions produce runtime GAP rows. Long sleeves D16 and larger retain both
printed l1 intervals: the second station is 2*l1 from the mounting face.
The independent bore check uses the printed H7 interval, from nominal to
nominal plus the tabulated upper deviation, inclusive, with a 0.000001 mm
measurement allowance at either limit to accommodate floating-point error. Flange thickness uses an independent
face-distance probe on the annulus, away from the sleeve and mounting holes;
its geometry validation is pending CI. No geometry verification, overlay, public
proof or preview has been produced locally. This generator is not Checked.
See LANE-NOTES.md for outstanding scope and source mapping.

The US p.295 `-MB` option registers supplied set screws as accessory metadata:
two screws for standard sleeves, four for long sleeves. Thread and length
follow the alteration table. Black oxide and black anodized supports include
black oxide 4137 alloy steel screws; other finishes include stainless steel
screws. Supplied screws are not modeled and receive no geometry pass.
Only one `-MB` suffix is accepted; other alterations are refused.

Round tapped mounting types STHRBT, STHRT and SSTHRT accept only 8M, 10M,
12, 15, 16, 20, 25 and 30 (p.294 starred sizes). M1 is represented by
nominal-diameter cylinders with an independent diameter check. Thread
helices remain a declared GAP; no thread-form verification is claimed.

Front-face diagnostic overlays are registered for every round size in `src/proof.py`.
They use the shared p.294 front schematic, a 0.570 pt outline, and the printed
H horizontally and mounting pitch P vertically. Vector bounds and opposing
mounting-circle centers are recorded in data/front-calibration.csv, cited to
the printed pages in sources.toml. The proof reports independent x/y scales,
their ratio and half-stroke uncertainty at their mean scale. Unequal scales
remain visible; no anisotropic correction or model tuning is applied. Sleeve circles behind X=0 are not section edges;
the comparison is a declared diagnostic GAP, pending CI and side overlays.

Round thick-sleeve types STHRBN, STHRN, SSTHRN, STHRNA, STHRND,
STHRBNL, STHRNL and SSTHRNL use a separate recipe and the US p.296
catalog tables. Standard steel/stainless sizes: 8, 10, 12, 13, 15, 16,
20, 25, 30, 35, 40, 50. Long sleeves: 12, 16, 20, 25, 30, 35, 40, 50.
5056 aluminum finishes: 8, 10, 12, 16, 20, 25, 30 only.
The p.297 MB table prints M8 x 6 screws for sizes 40/50, consistent
with the p.296 M8 support taps. Supplied screws remain metadata only.
Thick-sleeve front overlays use the p.296 shared schematic, 0.608 pt
outline. They remain diagnostic GAPs; side overlays remain outstanding. Both round
and square families now use independent H/P references. Reproduce calibration
with `python3 -m vendors.misumi.sth.flanged-shaft-support.src.measure_front PDF_DIR`,
where PDF_DIR contains the supplied 0294.pdf and 0296.pdf. This prints CSV
and changes no files; the optional PDF dependency is needed only for extraction.

Square standard and long-sleeve supports (2019 US p.294) now have a separate
`sth-square` recipe: STHSB, STHS, SSTHS, ATHS, STHSBL, STHSL and SSTHSL.
The circular rim is trimmed by four named diagonal flats using printed K.
The independent checker measures K between opposite flat faces. Availability
follows the square columns, including no SSTHS in sizes 3–5. These recipes
and diagnostic overlays await CI; this is not a Checked generator.

Thick square supports STHSBN, STHSN, SSTHSN and their long sleeve L types
use the 2019 US p.296 common dimensions and K column. SSTHSNL12 is not
available. Supplied MB screws for D40/50 are M8 x 6 (p.297); the earlier
M6 metadata was a transcription error. Geometry and overlays await CI.

Material composition and surface treatment are independent runtime GAP rows
for every accepted support and MB accessory. The checker reads the cited
ordering tables directly; reader metadata and nominal geometry cannot prove
these manufacturing requirements. `NONE` means the catalog lists no surface
treatment, rather than a verified untreated surface.

Front proof dimension rows now measure each mounting-hole diameter, both P
pitches and both square-flange K widths from section edges. Missing or open
hole loops and absent flats produce missing measurements. These section
measurements do not resolve the shared catalog schematic distortion or
replace the independent runtime specification checks.

The front proof also measures bore D from one closed central section loop.
Its symmetric comparison uses the midpoint and half-width of the printed H7
limits, plus a 1e-6 mm measurement allowance. The row names this derived
reference explicitly; it is not a replacement nominal diameter. Missing, open,
displaced or duplicate central loops yield no bore measurement. The source
remains p.294 for standard sleeves and p.296 for thick sleeves.

The runtime check independently measures L/L1 between the mounting face and
the annular sleeve end face. Its probe lies between bore D and sleeve D1;
a correct bounding-box length alone cannot pass this row. Missing end-face
measurements fail. Sources are the standard sleeve table on p.294 and the
thick sleeve table on p.296, including their long-sleeve columns.
