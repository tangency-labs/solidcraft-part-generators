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
position A is a runtime GAP. Combined SC/FC and two-location flats remain unmodelled.
