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
