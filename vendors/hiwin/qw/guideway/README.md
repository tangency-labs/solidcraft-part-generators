# HIWIN QW catalogue foundation

This is an **incomplete, unregistered catalogue foundation**, not an insertable
SolidCraft generator. No geometry or proof has been validated. It must not be
published as Checked. The intended generator id is `hiwin.qw.guideway`, version
0.1.0.

The source is HIWIN Linear Guideway G99TE24-2410 (2024), chapter 2-7.
`data/dimensions.csv` transcribes every dimensional column and both mass columns
for QWH17/21/27/35CA (printed p.129) and QWW17/21/27/35CC (printed p.130).
`data/rails.csv` records p.128 length rules. Each row cites its source and printed
page. A dash is retained as not applicable, never converted to zero.

`src/catalogue.py` independently recognises p.120 block, rail and matched assembly
codes, including special requests and options. Recognition does not promise
geometry for special requests. Equal-end-distance non-standard rails use Eq.2.3
with positive E no greater than P/2; a particular custom E needs manufacturer
confirmation. No rail is joined beyond the printed 4000 mm maximum.

Outstanding work includes the recipe, Rhai reader, every measured check row,
vector outline extraction and proof clips, registration, shots and CI builds.
Mass checks require a declared GAP until density and the material composition of
the assembled block are supported by an authoritative source. No density is
inferred from a bounding box. No drawn-only dimension has been invented or
back-solved.

Additional catalogue tables now cover lubrication drilling and o-ring limits
(p.124), seal and scraper thicknesses (p.125), nominal and maximum protection
lengths (p.126), and installation shoulder/fillet limits (p.127). Installation
limits describe the mating support; they are not radii to add to the part.
`Part.protection` exposes the selected protection's printed lengths, including
maximum screw/lip projection, independently of the base block length.

`src/check.py` implements rail envelope and coaxial hole-pattern measurements
from actual body bounds and cylindrical faces. It refuses blocks and assemblies
until their measurement hooks exist. It does not yet check the rail section,
counterbore floor depth or masses, and is not a complete spec check. Tests use
synthetic measurements solely to verify that missing or wrong geometry fails;
these are not evidence that a QW model has been built.
