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
