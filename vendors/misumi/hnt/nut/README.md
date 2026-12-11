# MISUMI HNTT pre-assembly and HNTA post-assembly insertion nuts (6 and 8 series)

Version 0.1.0 supplies a named, parameterised SolidCraft recipe and code reader
for the 2019 US catalogue pp.2756 and 2796. Both rows need review. No SolidCraft
insertion, geometry check, preview or public proof has been run in this lane.

HNTT6 accepts M3, M4, M5 and M6; HNTT8 accepts M4, M5, M6 and M8.
PACK-HNTT6 and PACK-HNTT8 accept the same explicit thread sizes and insert one
nut with package quantity 100 in metadata. Omitted threads on plain HNTT6 and
HNTT8 default to M6 and M8 respectively, as printed. Other thread sizes are
refused as not sold on MISUMI US (2019 US catalogue). HNTTSS6-6 and HNTTSS8-8 are the printed 303 stainless steel equivalents;
HNTTZ6-6 and HNTTZ8-8 add the printed thread-locking resin coating. They
share the nut envelope. HNTTSN and HNTTV are explicitly outside this brief;
they are not claimed to be unsold.

The catalogue calls these **pre-assembly** nuts. The plain and resin-coated types are 1010 carbon steel with trivalent
chromate; HNTTSS is 303 stainless steel equivalent without a listed treatment. No mass or density is printed: there is no mass
specification row and no invented density or independent mass guarantee.
The thread is a through hole at the nominal M diameter, without a helix.
Thread lead-in and coating thickness have no dimensioned drawing and are not
modelled. Shared seating geometry is read from the HFS extrusion's
`data/series-common.csv`; it is never stored again as authoritative nut data.

The recipe extrudes `SeatingSection` along X from 0 to length; width is centred
on Y, back is Z=0 and the neck top is Z=thickness. `NominalThreadHole` cuts along
Z at X=length/2, Y=0. Printed length, width, neck, shoulder and total thickness
are parameters. Named drawn-only flank and round measurements are recorded in
`data/outline.csv`, with two printed scales and half-stroke uncertainty.
Printed labels win over the reused side artwork. The shoulder and neck drawing
positions conflict with those labels, particularly on HNTT8; circular rounds
also approximate anisotropic artwork. No dimension was back-solved or tuned.
The side outline is a declared GAP until reviewed against a built part.

`src/check.py` measures every printed dimension and the nominal hole, never the
design's tables. `src/proof.py` defines an outer side-section overlay for each
size at X=1, away from the hole: the .567 pt solid outline excludes the .283 pt
hidden lines. The diagnostic overlay retains the drawing's isotropic scale,
so distortion remains visible. No drawing-match guarantee is claimed.
Run `tools/proof HNTT6-6 --public` and `tools/proof HNTT8-8 --public` on a
permitted CI worker after building and checking every code in `codes.txt`.

Not made, endorsed or checked by MISUMI.


Version 0.2.0 adds a separate `hnta-nut` design for HNTA6 and HNTA8
**post-assembly** insertion nuts, from 2019 US pp.2759 and 2799 (right halves
of the supplied 2758 and 2798 PDFs). HNTT rows and proofs are unchanged.
HNTA6 accepts M3/M4/M5/M6; HNTA8 accepts M4/M5/M6/M8, including PACK
quantities of 100. HNTAV, HNTAZ and HNTASS accept only M6 or M8 respectively;
they share the printed geometry. No omitted-thread default is printed.
Materials and finishes are in `data/hnta-types.csv`. No mass or density is
printed, so there is no mass check. Nominal cylindrical threads omit helices,
lead-in, adhesive and coating thickness (no dimensioned drawings).

The side profile uses named parameters and drawn-only rounds/flanks. Printed
labels win over schematic artwork; side outline is a declared GAP. Two-axis
scales and half-stroke uncertainty are in `data/hnta-outline.csv`. HNTA8 has
one derived tip round (0.19 from measured 0.296566 ±0.118109) to fit adjacent
rounds. All other measured values are unchanged. Slot geometry is read only
from the HFS series table. Both configurations need review; CI must build,
check and generate public proofs with `tools/proof HNTA6-6 --public` and
`tools/proof HNTA8-8 --public`. No built-part verification is claimed.

HNTASN6 and PACK-HNTASN6 also share the printed HNTA6 geometry and accept
M3/M4/M5/M6; their material is 316 stainless steel (sintering), untreated.
HNTASN8 is excluded: its printed T=6.0 differs from HNTA8 T=6.5.
