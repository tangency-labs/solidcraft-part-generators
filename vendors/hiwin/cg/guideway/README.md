# HIWIN CG guideway catalogue groundwork

Catalogue: HIWIN Linear Guideway, G99TE24-2410 (2024), chapter 2-8, printed pages 130–149.

This folder is incomplete and is not an insertable generator. It contains cited dimension transcriptions and independently testable ordering rules. See LANE-NOTES.md for outstanding model and proof work. No geometry, mass or drawing comparison has passed.

`src/check.py` inventories the transcribed printed geometric labels separately
from any future design tables. Its evaluator requires independent measurements:
missing values fail, and mass rows are declared GAPs pending a cited material
density. The rail-only measurement adapter extracts body bounds and cylinder axes from
SolidCraft results, checking every station and both end distances. Circular boundary edges independently measure top counterbore and bottom blind-hole
depths at every station. Thread pitch and block/assembly dimensions remain unmeasured.
Synthetic regression tests exercise this adapter; no built model has been checked.
Bottom-mounted rails use the distinct dimensions on printed page 149.
Matched rail-set numerals are preserved by the ordering-code parser; special E
parts are refused with the requirement for a separate manufacturer drawing.
