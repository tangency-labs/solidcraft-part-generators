# MISUMI US linear shafts (draft)

Straight SFJ, SSFJ, PSFJ, PSSFJ and h5 counterparts, 2019 US printed pages 202–203.
The recipe makes a named shaft section and extrusion, along +X. Tables are generated from cited data.
Economy E-/C- codes are refused, naming the standard US code where the supplied lookup found one.

This draft models straight stock, RSFJ black-chrome stock and ZSFJ fixed-length
stock. RSFJ uses its own diameter and length ranges; ZSFJ accepts only its
five printed diameter/length pairs. LKC is supported for variable-length stock.
ZSFJ alterations are refused as not modelled. End chamfers are not modelled:
the table gives an upper bound rather than a unique chamfer. General tolerances refer to
p.198, which is outside the supplied pages. Single-location SC wrench flats are supported for D=6–50 (RSFJ through D=30), including SC=0 and combination with LKC. W and axial length l1 come from p.203. Two named planar cuts remove exact circular segments; W is checked between the flat faces and l1 is independently inferred from removed volume. The SC position probe is a declared GAP. Other geometries and alterations remain unfinished.
No checks, proof or preview are claimed: these require CI. See LANE-NOTES.md at repository root.

Single-location FC set screw flats use the printed p.203 depth h: D3–5: 0.5,
D6–18: 1, D20–40: 2, D50: 3 mm. FC and A use whole millimeters; FC must
be positive and at most 3D, with FC at most L/2 when FC exceeds 1.5D.
A is zero or at least 2 mm, and the cut must fit in L. LKC may be combined
with FC-A. The separate recipe makes one named planar cut. Depth is checked
against the opposite cylindrical tangent, and axial length from removed volume;
position A is a runtime GAP. Combined SC/FC and two-location wrench flats remain unmodelled.

Two-location WFC-A-E set screw flats use the same per-diameter depths. A is
measured from the left end; E is measured from the right end. WFC, A and E
use whole millimeters. WFC is positive and at most 3D; if it exceeds 1.5D,
2WFC must be at most L/2. A and E are zero or at least 2 mm, and machined
areas must have more than 2 mm between them (p.203). LKC may be combined.
The catalog specifies random relative orientation: the two named recipe cuts
are depicted coplanar for appearance only, with no guaranteed angle. Both
depths and total removed volume are checked; A, E and relative orientation
are declared runtime GAPs. Total volume establishes the combined cut length,
not either individual cut length or position.

WSC is refused with a source conflict: p.203 prints WSC+W+l1+2<L,
while its drawing locates two l1 cuts using WSC and X. W denotes the
transverse wrench width. No replacement ordering rule is inferred.

The cited type headers on US pages 202, 204, 206, 208, 210, 248 and 252
also identify valid families whose geometry is not implemented.
`data/unmodelled.csv` records these separately from unknown types. Both
the independent reader and every recipe reader refuse them as
"valid type, not modelled". This is an availability classification, not
a claim that their sizes, options or geometry have been validated.
