# MISUMI US oil-free bushings (draft)

Generator `misumi.ofb.oil-free-bushing`, version `0.1.0`, uses the 2019
MISUMI US catalog. Dimensions come from the cited catalog pages, without
manufacturer CAD or dimensional data from the workbench generator.

| Printed page | Source | Types with recipes | Size/length samples |
| --- | --- | --- | --- |
| 442 | S442 | MPBZ | 205 |
| 443 | S443 | MPBZU | 83 |
| 446 | S446 | MPGZ, MPKZ | 66, 50 |
| 447 | S447 | MPTZ, MPTSZ, MPTNZ | 43 each |
| 449 | S449 | SHBZ, SHBR, SHFZ | 56, 56, 43 |
| 450 | S450 | SHTZ, SHTNZ | 25 each |

Recipes use named SolidCraft barrel, bore, shoulder, flange, flat, clearance
and counterbore features. Separate designs own straight, shouldered, round
flange and compact flange topologies, with two-hole and four-hole flange
patterns separated. Each configuration belongs to one reader. Diameter,
length and shoulder thickness fits use the midpoint of the printed limits.
The independent Python checks read `data/`, never the design tables.

Compact flanges use nominal D+6 flat spacing and printed A/F mounting
coordinates. Independent checks require actual width, mounting coordinates,
clearance and counterbore diameters, depths, thickness, bore and barrel
measurements. Missing geometry fails these checks. Printed end treatments
remain explicitly sourced runtime GAP rows; they are not implemented.
No mass or density is claimed. Graphite distribution and surface texture
are omitted. Bronze types on pages 449–450 require lubrication.

The reader accepts only transcribed sizes and discrete lengths, with no
unlisted taps or alterations. Every E-/C- code is refused as
"not sold on MISUMI US (2019 US catalogue)". The supplied availability
lookup is preserved in `data/refusals.csv`; it supplies no dimensions.
Refusals name a US standard counterpart only where the lookup found one.
Known types without recipes receive an explicit valid-type refusal; their
sizes and options are not generally validated. These include MPSZ,
thrust washers and housing types. See the lane notes for the full inventory.

This port is incomplete. Native insertion and measurement of the latest
configurations require CI. End details, remaining geometries and ordering
options, per-size drawing overlays, public proofs and preview remain
outstanding. No Checked or Reviewed status is claimed.

MPKZ thrust bushings (2019 US p.446) use the two-hole and four-hole round
recipes. The independent `data/thrust-flange-sizes.csv` records all 13 sizes
and 50 listed lengths, F7/m6 fits, flange thickness limits and counterbores.
End treatments and supplied screws are omitted; end dimensions remain GAPs.
Native geometry validation and rendered drawing overlays remain outstanding.

MPSZ ordering data is independently inventoried in
`data/countersunk-thrust-sizes.csv` (S446, printed 2019 US p.446):
13 sizes and 50 size/length combinations, F7/m6 limits, H, t, P.C.D.,
d1 (mouth), d2 (clearance), h and screw designation. This inventory does
not enable insertion: countersunk recipes and independent geometry checks
are still required. MPSZ remains explicitly refused as not modeled.

Straight MPBZ/MPBZU front-section proof hooks now cover every listed size,
including A wall variants, using the p.442/443 front artwork at X=0. Each
size scales the shared artwork using its printed outside diameter. These
are diagnostic overlays: schematic bore proportions do not override printed
fit limits, and the front view cannot verify axial end details. Native
sections, rendered overlays and public proofs still require CI validation.
MPGZ and MPKZ also have diagnostic front hooks for all 27 listed sizes
and 116 size/length combinations (S446, printed US p.446). MPKZ selects
the two-hole or four-hole artwork from its printed mounting count. Each
size uses printed H in both axes at X=0. These hooks do not validate axial
end details or certify schematic bore, mounting or graphite proportions.
All currently modeled families now have diagnostic front drawing hooks.

SHTZ and SHTNZ front hooks cover all 16 listed sizes and 50 size/length
combinations (S450, printed US p.450). Round flanges use H in both axes;
compact flanges use nominal D+6 horizontally and H vertically. Separate
axis scales expose schematic distortion: for SHTNZ6-15 the x/y scale
ratio is 1.197726, so the artwork is not to scale against these labels.
Printed labels win. These diagnostic hooks do not establish a drawing
match or verify mounting geometry, end details or native insertion.

MPTP (round) and MPTNP (compact) use the printed G6 bore table on 2019 US
p.447 (S447), including all nine sizes and 21 size/length combinations per type.
Their named features share the existing flange recipes; the independent checker
uses G6 limits rather than F7. End treatments remain declared GAPs.

MPTSZ (square) and MPTNZ (compact) have per-size diagnostic front hooks
on p.447 (S447). Square sections scale the retained circular H envelope
in both axes; compact sections use nominal D+6 horizontally and H vertically.
Small and large artwork groups follow the printed size boundary at d=13/16.
The proof notes report the x/y scale ratio and half-stroke uncertainty.
These hooks await native section extraction and rendered overlay validation.

The preparatory MPSZ checker in `src/countersunk.py` covers all 13 sizes
and 50 listed lengths on printed US p.446 (S446). It checks independently
supplied bore, barrel, length, flange, mounting coordinates, countersink mouth,
clearance and depth measurements. Missing measurements fail. It requires a
conical recess, so cylindrical counterbores cannot satisfy it. This checker
is not registered for insertion: the native measurement adapter and MPSZ
recipe remain outstanding, and all MPSZ codes are still refused.
