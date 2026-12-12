# HIWIN QH catalogue evidence

This directory is incomplete preparation for `hiwin.qh.guideway` version 0.1.0.
It is not registered, insertable, Checked or ready for publication.

The only source is HIWIN Linear Guideway G99TE24-2410 (2024), printed
pages 94 and 103–106. Printed page numbers are used throughout; the full
catalogue's one-based PDF page number is printed page + 3.

`data/blocks.csv` expands the merged dimension-table cells for all 44 listed
block variants. `data/rails.csv` records the six shared rail sections from
page 103. `nominal_hole` records the nominal thread diameter for A/C mounting
or the printed clearance diameter for B mounting; `thread_depth` is populated
only where the table explicitly prints M×l. `NONE` means absent, not zero.
Mass columns use kg and kg/m, respectively. Other dimension columns use mm.

`src/catalogue.py` decodes ordering fields independently of future design
tables. It retains special-part and accessory requests; it does not certify
that a rail length is orderable or that requested geometry is supported.
It must not be used as the insertion reader without those additional checks.

Not guaranteed: all geometry, drawn-only raceways and rounds, rail length
availability and end-distance rules, accessory geometry and lengths, mass
validation, accuracy and preload performance. No density is assumed. Printed
block and rail masses remain unverified GAPs, not passes. No drawing scales
or vector measurements have yet been established. No geometry has been
back-solved or tuned. No manufacturer CAD or imagery was used or included.

Not made, endorsed or checked by HIWIN.
