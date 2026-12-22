# HG ordering-code audit

Source S7, HIWIN Linear Guideway G99TE24-2410 (2024), section 2-1-3,
printed pp.22–23. Page 22 introduces interchangeable and non-interchangeable
parts; page 23 supplies the three model-number forms and notes below.
This audit uses the supplied catalog pages, not product pages or photographs.

| Field | Printed rule and implementation |
|---|---|
| Block type | W flange, H square, L low square. HGL availability comes from p.39, not an assumption that all sizes exist. |
| Size | 15, 20, 25, 30, 35, 45, 55, 65; block combinations also require a dimension-table row on pp.38–42. |
| Load | C heavy, H super heavy; the dimension tables exclude size 15 H. |
| Block mounting | A top, B bottom, C top or bottom. HGH/HGL tables list A; HGW tables list A/B/C. |
| Special block | E in the block field is refused as not modeled; no standard geometry is claimed. |
| Assembly count | Digits before rail mounting give blocks per rail. Zero is refused. The blocks must fit the rail at the length of the ordered protection (p.34 Table 2-1-20, p.213 table (1)). The drawn gap is the grease fitting G (pp.38-42) plus 5 mm where the rail has room, otherwise the room there is; the fitting itself refuses no set, because p.29 also allows it at the other end or on the side. |
| Rail mounting | R top, T bottom; the same symbols apply to interchangeable rails. |
| Rail length | Millimeters, 100 to 4000 (p.24 Table 2-1-1); p.37 Table 2-1-27 supplies standard Es and pitch; Eq.2.1 relates length to hole count and end distance. Equal ends and Es as a lower bound are generator conventions, not printed minimum-length rules. |
| Special rail | E after rail length is refused as not modeled. |
| Preload | Assemblies Z0/ZA/ZB; interchangeable blocks Z0/ZA. No preload field on interchangeable rails. |
| Precision | Assemblies C/H/P/SP/UP; interchangeable blocks and rails C/H/P. |
| Material | No symbol means carbon steel; M stainless, limited by note 5 to HG15C/HG20C/HG25C (rails sizes 15/20/25). |
| Matched rails | Roman numerals (I, V, X) identify matched rails per axis, note 1. All such axes are refused as not modeled. No limit on the number of rails is inferred from the example II. |
| Dust protection | No symbol means standard end and bottom seals. ZZ, KK and DD are mutually exclusive protection choices, note 2. The high-dust codes SH, ZH, DH, KH, SW and ZW (pp.29, 32-33) are refused as not modeled. |
| Other accessories | E2 self-lubrication, SE metallic end cap; geometry is not modeled. RC reinforced cap is refused as not modeled. Interchangeable rail accessory vocabulary is RC only. |

The independent Python parser is in `src/catalogue.py`; the insertion reader
is `parametric/hg-guideway/generator.rhai`. Tests exercise computed rail lengths,
valid and refused field combinations, material limits and the sample codes.
They do not execute Rhai; CI must establish reader parity in SolidCraft.

The existing sample-code convention permits omitted preload and precision,
normalizes case and whitespace, and accepts combinations of accessory tokens
with `+` or `/`. The printed diagram gives field order and symbol vocabulary,
but does not expressly specify these input conveniences. They are parser
conventions, not additional claims about manufacturer ordering syntax.

Special E geometry, matched axes, high-dust codes and RC remain outside the modeled scope. Accuracy, preload,
seals and accessory suffixes do not establish corresponding physical detail.
