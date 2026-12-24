# MISUMI HNTT, HNTA, SHNTE and HNTASN8 insertion nuts and HNST stoppers (6 and 8 series)

Version 0.1.0 supplies a named, parameterized SolidCraft recipe and code reader
for the 2019 US catalog pp.2756 and 2796. CI builds and checks every code;
see [PROVENANCE.md](PROVENANCE.md) for the level and the public proofs.

HNTT6 accepts M3, M4, M5 and M6; HNTT8 accepts M4, M5, M6 and M8.
PACK-HNTT6 and PACK-HNTT8 accept the same explicit thread sizes and insert one
nut; the package quantity is not stored on the part. Omitted threads on plain HNTT6 and
HNTT8 default to M6 and M8 respectively, as printed. Other thread sizes are
refused as not sold on MISUMI US (2019 US catalog). HNTTSS6-6 and HNTTSS8-8 are the printed 303 stainless steel equivalents;
HNTTZ6-6 and HNTTZ8-8 add the printed thread-locking resin coating. They
share the nut envelope. HNTTSN (also PACK-HNTTSN) and HNTTV are printed on the same pages but
not drawn here: they are refused as valid types, not modeled.

The catalog calls these **pre-assembly** nuts. The plain and resin-coated types are 1010 carbon steel with trivalent
chromate; HNTTSS is 303 stainless steel equivalent without a listed treatment. No mass or density is printed: there is no mass
specification row and no invented density or independent mass guarantee.
The thread is a through hole at the nominal M diameter, without a helix.
Thread lead-in and coating thickness have no dimensioned drawing and are not
modeled. Shared seating geometry is read from the HFS extrusion's
`data/series-common.csv`; it is never stored again as authoritative nut data.

The recipe extrudes `SeatingSection` along X from 0 to length; width is centered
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
The public proofs are `PROOF-HNTT6-6.md` and `PROOF-HNTT8-8.md`.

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
from the HFS series table. The public proofs are `PROOF-HNTA6-6.md` and `PROOF-HNTA8-8.md`.

HNTASN6 and PACK-HNTASN6 also share the printed HNTA6 geometry and accept
M3/M4/M5/M6; their material is 316 stainless steel (sintering), untreated.
HNTASN8 is excluded: its printed T=6.0 differs from HNTA8 T=6.5.


Version 0.3.0 adds the HNST stoppers, the SHNTE stopper-integrated nuts and HNTASN8, each geometry that differs as its own
design under `parametric/`, so exactly one code reader takes each code. Every HNTT and HNTA code, row and proof is unchanged.
Sizes, codes and numbers are from the newest US catalog (2019 US pp.2756, 2757, 2796, 2797 and 2799).

| Design | Codes | Source |
|---|---|---|
| `hnst-stopper` | `HNST6`, `HNST8` (no thread: any `-M` is refused) | pp.2756, 2796 |
| `shnte-nut` | `SHNTE6-3/4/5/6`, `SHNTE8-3/4/5/6/8` (no default thread: a bare code is refused) | pp.2757, 2797 |
| `hntasn8-nut` | `HNTASN8-4/5/6/8`, `PACK-HNTASN8-4/5/6/8` (quantity 100) | p.2799 |

HNST is a polyamide frame stopper (black): outer 16.5 x 16.4 x 3.9 (6) or 20 x 19.4 x 3.6 (8), opening 14.2 x 15.2 or 17.2 x 17.2,
all printed. SHNTE is the 304 stainless steel nut with its polypropylene stopper: the nut's length, width, neck, shoulder and
thickness and the stopper's outline are printed. The stopper outline agrees with the HFS slot cavity (16.5 and 20) read from
`hfs/extrusion/data/series-common.csv`, which is never copied here (a test checks it). HNTASN8 prints T = 6.0, not HNTA8's 6.5, so it
is its own design; its drawn-only flanks and rounds are the HNTA8 ones from the one HNTA side drawing, read once from
`data/hnta-outline.csv`.

Drawn-only values (`data/hnst-outline.csv`, `data/shnte-outline.csv`, `src/measure_stopper.py`) are measured from the vector drawing
with a scale per axis from two printed dimensions of the same view and half-stroke uncertainty; the SHNTE side view is true to
scale (x/y ratio 1.00). None is back-solved except HNTA8's existing tip round. The SHNTE stopper thickness is not printed: it is drawn
from `crest_z` (where the flank meets the full width) to the printed shoulder, 3.41 (6) and 3.15 (8) against the standalone
HNST's printed 3.9 and 3.6: two different drawings, the printed HNST labels win for HNST. The printed nut width is the plateau the
stopper fuses to, so its check is a declared gap. The thread is a nominal cylindrical hole. HNST's clip tabs, notches and bowed
side are drawn but not dimensioned and are not modeled. The same goes for the rounded outer corners of the SHNTE and HNTE stopper
and the small nib at the middle of each of its two end sides: that stopper has square corners and no nibs. No mass is printed for any of these parts.

**Not modeled.** SHNST6 and SHNST8 (metal stoppers) are one isometric sheet clip with three overall sizes (14 x 7 x 6.3 and
17 x 8 x 9.1) and no section, sheet thickness or bend radius: they are left out, and refused by every reader. HNTE6/HNTE8
(carbon steel body, same drawing as SHNTE) and the other siblings (HNTAT, HNTBT, HNTF, HNKK, HNAST, HNBST, HNTJ, HNTC, HNTHSN,
HNTU) are not claimed.

Version 0.4.0 adds HNTE6 (M3/M4/M5/M6) and HNTE8 (M4/M5/M6/M8)
to the existing `shnte-nut` design, from the same 2019 US pp.2757/2797
drawing. The main body is 1010 carbon steel with trivalent chromate;
the stopper is polypropylene. No bare-code default or PACK code is printed.
The existing printed dimensions, drawn-only values and declared gaps apply.
No mass is printed. The HNTU continuation is described below; see LANE-NOTES.md.

The 0.4.0 continuation adds HNTU6/8, HNTUV6/8, HNTUZ6/8 and SHNTU6/8,
with the printed PACK-HNTU and PACK-SHNTU availability. Explicit thread
sizes are mandatory. `hntu-nut` covers carbon steel and SHNTU6;
`shntu8-nut` has the distinct printed L1=5.5 hole center. Availability,
dimensions, vector scales and gaps are recorded in the root LANE-NOTES.md.
Ball, spring, internal recess and small shoulder detents are not modeled;
the diagnostic outline is a GAP. SHNTU8 has a material CONFLICT (316 in the
ordering table versus 304 in the material table). No material grade guarantee
is made for it. No mass or density is printed.

Version 0.5.0 adds the 5 series (slot 6, for HFS5 20, 25 and 40 mm extrusion) of two existing designs: the pre-assembly
insertion nut HNTT (2019 US p.2710) in `hnt-nut` and the post-assembly insertion nut HNTA (2019 US p.2714) in `hnta-nut`.
Both are new rows keyed `5` in the existing tables; every code of the 6 and 8 series, every row and every recipe row is
unchanged (`tests/test_hnt_5series.py` pins them).

| Codes | Threads (M) | Printed size (L x W, neck, T, E) |
|---|---|---|
| `HNTT5-M`, `PACK-HNTT5-M` (quantity 100) | 3, 4, 5; a bare `HNTT5` means `HNTT5-5` | 10 x 10, 5.8, 4.1, 3.3 |
| `HNTTSS5-5`, `HNTTZ5-5` | 5 only | same |
| `HNTA5-M`, `PACK-HNTA5-M` (quantity 100), `HNTASN5-M`, `PACK-HNTASN5-M` | 3, 4, 5 (no default: a bare code is refused) | 15 x 8, 5.8, 3.2, 2.5 |
| `HNTAV5-5`, `HNTAZ5-5`, `HNTASS5-5` | 5 only | same |

The 5 series slot values (mouth 6, cavity 12, depth 6) are read from the HFS extrusion table, profile 2020, never copied.
Flank positions and rounds are drawn-only, measured from the vector side view like the 6 and 8 series; the HNTT5 tip round
(0.12 from 0.195), the HNTA5 tip round (0.105 from 0.155) and the HNTA5 crest round (0.75 from 0.770) are derived, each inside
its half-stroke uncertainty, so that the rounds fit between the flank and the printed shoulder.

Left out, with the reason: HNTTV5 and HNTTSN5/PACK-HNTTSN5 (printed on p.2710, not modeled, like their 6 and 8 series on pp.2756 and
2796; HNTTSN5 prints a different E and T), HNTTBS5 (sheet-metal type, not modeled), HNTF5, HNTAT5, HNTBT5 and the stoppers HNAST5, HNBST5,
HNST5, SHNST5 (stopper or set types), HNTAJ5 and the other siblings. HNTA5-5 has a thin wall near the tap (printed note).

Version 0.5.1 corrects refusals and one loose spelling; no printed ordering code changes. `HNST5` (p.2711), `HNTTV5/6/8`,
`HNTTSN5/6/8` and `PACK-HNTTSN5/6/8` are printed, so they are refused as not modeled instead of as unsold or unknown. The
hyphen before M is required, as printed: SolidCraft read `HNTT66` as `HNTT6-6`, which the checker refused. The refusal names the
printed code (`HNTT66: did you mean HNTT6-6?`).

Version 0.5.2 records the catalog re-read (`review.toml`); no part changes. The spring nut dimensions (HNTU, SHNTU) now have a
`sources.toml` row each, so the provenance table and the review cover them. `src/measure_stopper.py` took the flank angle from the wrong
axis, which gave the right back round only for the 45 degree flank of the SHNTE8. With the angle corrected, the SHNTE6 back round reads
1.000 mm, not the 0.721 mm in the table and the design.

Version 0.6.0 gives new `SHNTE6` and `HNTE6` parts that 1.0 mm back round.

Version 0.6.2 corrects the stopper material of `HNTE6`, `HNTE8`, `SHNTE6` and `SHNTE8` to polypropylene. It was read as polyamide
from the 2019 files of pp.2757 and 2797; MISUMI's newer files of the same pages (`2019_US_2756_001.pdf`, `2019_US_2796_001.pdf`,
February 2021) print polypropylene and are now the cited ones. Nothing else printed on the four pages changed: every size, thread and
code stays, the shape is the same, and the HNST stopper is still polyamide. No density is printed or stored, so no mass changes.

Version 0.7.0 adds the post-assembly spring nuts in the new design `hntp-nut`: the 5 series (2019 US p.2716), the 6 series
(p.2760), the 8 series (p.2800) and the PACK-HNTP table of p.2720. No released code, table row or reply changes.

| Codes | M, 5 series | M, 6 series | M, 8 series | L1 (5, 6, 8) |
|---|---|---|---|---|
| `HNTP` | 3, 4, 5 | 3, 4, 5, 6 | 3, 4, 5, 6, 8 | 6, 6, 8 |
| `HNTPV`, `HNTPZ` (thread locking) | 5 | 6 | 8 | 6, 6, 8 |
| `SHNTP` (316 stainless, sintering) | 3, 4, 5 | 3, 4, 5, 6 | 4, 5, 6, 8 | 6.5, 6.5, 8.5 |
| `PACK-HNTP` (quantity 100) | 3, 4, 5 | 3, 4, 5, 6 | 4, 5, 6, 8 | 6, 6, 8 |
| `PACK-SHNTP` (quantity 100) | 3, 4, 5 | 3, 4, 5, 6 | 4, 5, 6, 8 | 6.5, 6.5, 8.5 |

The thread is mandatory (a bare code is refused). Printed L x B, A, T, E: 17 x 8.3, 5.8, 3.8, 3.2 (5); 17 x 11.5, 7.8, 6.8, 6.3 (6);
20 x 14.5, 9.8, 7, 6.3 (8). L1 is measured from the end away from the ball. The tip face half width and the flank height are not
printed; they are scaled from each side view (2.52 / 2.3, 3.5 / 4.4, 4.3 / 4.6 mm) and never counted as checked. The 5 series
half width (measured 2.526) is an exception, rounded down to 0.01 mm instead of 0.1: the
modeled hole is the nominal M5 cylinder, which at 2.5 would only touch the flank edges. Ball, spring,
their recess and the shoulder detents are not modeled.

## Shape revisions

A part saved in a design keeps the shape it was inserted with, also after a link update; insert the code again for the newest shape
(`docs/designs.md`, "Shape revisions"). `shnte-nut`:

- 1: as first released; the two long lower edges of the 6 series nut are rounded 0.72 mm.
- 2 (0.6.0): those rounds are 1.0 mm (`SHNTE6`, `HNTE6`). The 8 series is unchanged.

## Leaf spring, short and lock nuts of the 6 series (0.8.0)

From 2019 US p.2760 (HNTAP6, SHNTAP6) and p.2761 (the others): leaf spring nuts HNTAP6 and SHNTAP6 (M3 to M6), short nuts
HNTAJ6 and PACK-HNTAJ6 (M3 to M6, 10 long), lock nuts HNTR6 and HNTRSN6 (M3 to M6),
HNTRZ6 (M6) and the lock nut with leaf spring HNTRP6 (M6). No default thread is
printed, so a code without one is refused. Two designs: `hnt6-post-nut` and
`hnt6-lock-nut`.

All have section letters 11.5 wide, 7.8 neck, 5.5 to the shoulder and 6.3 overall,
and are 17 long except HNTAJ6. A lock nut has the set screw axis 3.5 from the X = 0
end and the thread axis 6.5 from the far end. The thread of the other nuts is on the
drawn center line. Holes are plain nominal cylinders.

The tip face width and the flank height are scaled from each drawn side view and are
never checked. Corner rounds, the leaf spring, the loose set screw and coatings are
not modeled.

