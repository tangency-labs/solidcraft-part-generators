# HIWIN CG guideway catalog groundwork

Catalog: HIWIN Linear Guideway, G99TE24-2410 (2024), chapter 2-8, printed pages 130–149.

This folder is incomplete and is not an insertable generator. It contains cited dimension transcriptions and independently testable ordering rules. See LANE-NOTES.md for outstanding model and proof work. No geometry, mass or drawing comparison has passed.

`src/check.py` inventories the transcribed printed geometric labels separately
from any future design tables. Its evaluator requires independent measurements:
missing values fail, and mass rows are declared GAPs pending a cited material
density. The rail-only measurement adapter extracts body bounds and cylinder axes from
SolidCraft results, checking every station and both end distances. Circular boundary edges independently measure top counterbore and bottom blind-hole
depths at every station. The block adapter measures envelope W/L and, for A mounting, the four-hole B/C/B1/M pattern and each labeled blind-hole depth l. These checks use translated body bounds, cylinder axes and circular boundary edges; they do not infer assembly H from block thickness. CC/HC six-hole patterns also measure C1 and every hole position. Other block dimensions and rail thread pitch remain unmeasured. The assembly adapter measures every block’s H/H1/N/W/L relative to the unique lowest closed body (the rail), checks both overhangs, body counts, rail-end fit and block overlap, and refuses ambiguous or invalid bounds. Remaining assembly dimensions still fail explicitly.
Synthetic regression tests exercise this adapter; no built model has been checked.
Bottom-mounted rails use the distinct dimensions on printed page 149.
Matched rail-set numerals are preserved by the ordering-code parser; special E
parts are refused with the requirement for a separate manufacturer drawing.

Double-seal block codes (`+DD`) use the overall length in printed page 141,
table 2-8-18, rather than the standard block length. The separate DD+CS column
is preserved in `data/seal-lengths.csv`; sealed assemblies remain refused.
Page 141 does not establish hole offsets from the extended block ends, so
those longitudinal position rows are declared GAPs. Transverse positions,
pattern spans, diameters and measured depths remain independently checked.

Cover-strip codes (`+CS`) additionally require the eight printed dimensions
of the standard plastic end jig and covered rail on page 149, section (6).
The checker does not substitute the bare rail height for HC. These rows fail
until independently measured geometry is available. The optional metal end jig
has its own cited transcription, but no ordering selector is claimed for it.

Assembly checks additionally request faces and edges separately for each uniquely
named measured body. They associate replies by measured bounds, without using
component names to choose the rail. Each block has its own mounting-pattern
and depth rows; the rail has every station, diameter and depth checked.
Missing or duplicate component replies cannot establish a passing hole row.
These adapters have synthetic regression coverage only, pending CI geometry.
