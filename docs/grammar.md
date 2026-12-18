# Ordering-code grammar

Each generator adds its own section here: the ordering-code fields, their allowed values and the catalog page each
comes from.

## hiwin.mg.rail-set

`MGN{size}{block}{blocks}R{length}[{preload}][{precision}][{material}]`, for example `MGN12H2R300Z0C`. Source: HIWIN
G99TE24-2410 (2024), printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| size | 7, 9, 12, 15 | p.88 table 2-4-19 (1) |
| block | C (standard), H (long) | p.78 |
| blocks | 1 to 4, and they must fit on the rail with 10 mm between them (both are limits of this design) | p.78 |
| length | whole mm; maximum 600, 1200, 2000, 2000 for sizes 7, 9, 12, 15 | p.85 table 2-4-15 |
| preload | none, ZF, Z0, Z1 | p.78 |
| precision | none, C, H, P | p.78 |
| material | none, M, HC, NC | p.78 |

Refused: special block or rail (`E`), any rails-per-axis symbol (a single rail has none), `+` accessories and MGW. Bolt
caps (p.82, sizes 12 and 15) are the `caps` insert option, not part of the code.

## misumi.gbn.belt-2gt

`GBN{L}-2GT-{W}`, for example `GBN188-2GT-60`. Source: MISUMI FA catalog 2019 US, p.1430 (High Torque Timing Belts, 2GT type).
The catalog prints the three fields of its part-number example (`GBN 200 2GT 60`); this generator joins them with hyphens.

| Field | Allowed values | Source |
| --- | --- | --- |
| L | the circumferential length in mm (also the belt number): only the 197 lengths printed for 2GT, 66 to 994 | p.1430 Type 2GT table |
| W | the width code: 40 (4 mm), 60 (6 mm) or 90 (9 mm) | p.1430 Belt Nom. Width |

Refused: any length or width code the page does not print (the refusal names the printed list) and the 3GT belts.

## misumi.cb.cap-screw

`{type}{M}-{L}`, for example `CB3-12`, `BCB4-8`, `FB4-10`, `SFB3-6` or `PACK-SFB2-6`. Source: MISUMI FA catalog 2019 US,
pp.2378 (CB), 2388 (BCB), 2389 (FB) and 2390 (SFB, PACK-SFB).

| Field | Allowed values | Source |
| --- | --- | --- |
| type | CB (socket head), BCB (button head), FB (flat head, steel), SFB (flat head, stainless steel), PACK-SFB (SFB in packs of 100) | pp.2378, 2388, 2389, 2390 |
| M | CB 2, 3, 4, 5, 6, 8; BCB 3, 4, 5, 6, 8; FB 4, 5; SFB 3, 4, 5; PACK-SFB 2 | the dimension tables |
| L | only the lengths the catalog prints for that type and size (CB 4 to 95, BCB 4 to 50, FB 10 to 40, SFB 5 to 30, PACK-SFB 4 to 6) | the Part Number tables |

L is the length under the head for CB and BCB and the overall length for the flat heads. Refused: any size or length the
catalog does not print (the refusal names the printed list), the stainless SCB and SBCB, the flanged BCBFB and BCBFS and
sizes above M8 (M10 and up).
