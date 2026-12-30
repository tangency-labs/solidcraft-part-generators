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
| length | whole mm; minimum 30; maximum 600, 1200, 2000, 2000 for sizes 7, 9, 12, 15 | p.79 table 2-4-1, p.85 table 2-4-15 |
| preload | none, ZF, Z0, Z1 | p.78 |
| precision | none, C, H, P; H and P not with ZF | p.78, p.81 table 2-4-6 |
| material | none, M, HC, NC | p.78 |

Refused: special block or rail (`E`), any rails-per-axis symbol (a single rail has none) and `+` accessories. Bolt
caps (p.82, sizes 12 and 15) are the `caps` insert option, not part of the code.

`MGW{size}{block}{blocks}R{length}[{preload}][{precision}][{material}]`, for example `MGW12H2R310Z0C`, is the wide guideway:

| Field | Allowed values | Source |
| --- | --- | --- |
| size | 2, 3, 7, 9, 12, 14, 15 | p.89 table 2-4-19 (2) |
| block | C (standard), H (long); size 2 has C only | p.78, p.89 |
| blocks | 1 to 4, and they must fit on the rail with 10 mm between them (both are limits of this design) | p.78 |
| length | whole mm; minimum 40; maximum 250, 250, 600 (stainless) or 2000 (carbon), 2000, 2000, 1800, 2000 for sizes 2, 3, 7, 9, 12, 14, 15 | p.79 table 2-4-1, p.85 table 2-4-15 and note 8 |
| preload | none, ZF, Z0, Z1; no Z1 for sizes 2 and 3 | p.78 and its note 7 |
| precision | none, C, H, P; H and P not with ZF | p.78, p.81 table 2-4-6 |
| material | none, M, HC, NC; sizes 2 and 3 only M, size 14 never M | p.78, p.85 notes 5 and 6 |

A refused MGW code names the rule and the code to order. The `caps` option covers sizes 12, 14 and 15.

## hiwin.fsi.ball-screw

`{start}{diameter}-{lead}{turns}-FSI[-{thread length}-{total length}-{accuracy}]`, for example `R32-10T4-FSI-800-1000-0.018`. Source: HIWIN S99TE22-2009,
printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | R, 1R (both are a single start) | p.39, example of p.35 |
| diameter, lead, turns | the models of the FSI table, without 14-4T3 and 16-2.5T4 | pp.67-69 |
| thread length | whole mm, from the nut length to the total length | p.39 |
| total length | whole mm, up to the longest shaft of the diameter and grade | p.36 Table 4.10 |
| accuracy | 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 | p.15 Table 4.2 |

Without the lengths the code is the nut alone. Refused: the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1,
C2, Q1) and every other start type.

## hiwin.fsv.ball-screw

`{start}{diameter}-{lead}{turns}-FSV[-{thread length}-{total length}-{accuracy}]`, for example `R32-6B2-FSV-800-1000-0.018`. Source: HIWIN S99TE22-2009,
printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | R, 1R (both are a single start) | p.39, example of p.35 |
| diameter, lead, turns | the models of the FSV table | pp.55-57 |
| thread length | whole mm, from the nut length to the total length | p.39 |
| total length | whole mm, up to the longest shaft of the diameter and grade | p.36 Table 4.10 |
| accuracy | 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 | p.15 Table 4.2 |

Without the lengths the code is the nut alone; 12 models with another rolled nut (p.162) need the lengths and an accuracy up to 0.018. Refused: the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1,
C2, Q1) and every other start type.

## hiwin.rsi.ball-screw

`{start}{diameter}-{lead}{turns}-RSI[-{thread length}-{total length}-{accuracy}]`, for example `R32-10T4-RSI-800-1000-0.018`. Source: HIWIN S99TE22-2009,
printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | R, 1R (both are a single start) | p.39, example of p.35 |
| diameter, lead, turns | the models of the RSI table | pp.70-71 |
| thread length | whole mm, from the nut length to the total length | p.39 |
| total length | whole mm, up to the longest shaft of the diameter and grade | p.36 Table 4.10 |
| accuracy | 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 | p.15 Table 4.2 |

Without the lengths the code is the nut alone. Refused: the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1,
C2, Q1) and every other start type.

## hiwin.fdi.ball-screw

`{start}{diameter}-{lead}{turns}-FDI[-{thread length}-{total length}-{accuracy}]`, for example `R32-10T4-FDI-800-1000-0.018`. Source: HIWIN S99TE22-2009,
printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | R, 1R (both are a single start) | p.39, example of p.35 |
| diameter, lead, turns | the models of the FDI table | pp.72-73 |
| thread length | whole mm, from the nut length to the total length | p.39 |
| total length | whole mm, up to the longest shaft of the diameter and grade | p.36 Table 4.10 |
| accuracy | 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 | p.15 Table 4.2 |

Without the lengths the code is the nut alone. Refused: the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1,
C2, Q1) and every other start type.

## hiwin.fsi.miniature-ball-screw

`{start}{model}-FSI-{thread length}-{total length}-0.008`, for example `R8-2T3-FSI-110-168-0.008`. Source: HIWIN S99TE22-2009, printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | R, 1R (both are a single start) | p.39 |
| model | 6-1.0T3, 8-1.0T3, 8-1.5T3, 8-2T3, 10-2T3, 10-2.5T3, 12-2T3, 12-2.5T3, 14-2T3, 14-4T3 | p.88-97 |
| thread length, total length | only the pairs of the model's own code table | p.88-97 |
| accuracy | 0.008 | p.88-97 |

The lengths are required: these screws are printed only complete, with both ends machined. Refused: 6-1T3 and 8-1T3 with the printed spelling
named, and the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1, C2, Q1).

## hiwin.fdw.ball-screw

`{start}{diameter}-{lead}{turns}-FDW[-{thread length}-{total length}-{accuracy}]`, for example `R32-10B1-FDW-800-1000-0.018`. Source: HIWIN S99TE22-2009,
printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | R, 1R (both are a single start) | p.39, example of p.35 |
| diameter, lead, turns | the models of the FDW table, without 32-10B2, 36-10B2, 40-5B1, 40-10B2 and 40-12B2 | pp.64-66 |
| thread length | whole mm, from the nut length to the total length | p.39 |
| total length | whole mm, up to the longest shaft of the diameter and grade | p.36 Table 4.10 |
| accuracy | 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 | p.15 Table 4.2 |

Without the lengths the code is the nut alone. Refused: the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1,
C2, Q1) and every other start type.

## hiwin.fdv.ball-screw

`{start}{diameter}-{lead}{turns}-FDV[-{thread length}-{total length}-{accuracy}]`, for example `R32-10B1-FDV-800-1000-0.018`. Source: HIWIN S99TE22-2009,
printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | R, 1R (both are a single start) | p.39, example of p.35 |
| diameter, lead, turns | the models of the FDV table | pp.61-63 |
| thread length | whole mm, from the nut length to the total length | p.39 |
| total length | whole mm, up to the longest shaft of the diameter and grade | p.36 Table 4.10 |
| accuracy | 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 | p.15 Table 4.2 |

Without the lengths the code is the nut alone. Refused: the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1,
C2, Q1) and every other start type.

## hiwin.rdi.ball-screw

`{start}{diameter}-{lead}{turns}-RDI[-{thread length}-{total length}-{accuracy}]`, for example `R32-10T4-RDI-800-1000-0.018`. Source: HIWIN S99TE22-2009,
printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | R, 1R (both are a single start) | p.39, example of p.35 |
| diameter, lead, turns | the models of the RDI table | pp.74-75 |
| thread length | whole mm, from the nut length to the total length | p.39 |
| total length | whole mm, up to the longest shaft of the diameter and grade | p.36 Table 4.10 |
| accuracy | 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 | p.15 Table 4.2 |

Without the lengths the code is the nut alone. Refused: the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1,
C2, Q1) and every other start type.

## hiwin.fsw.ball-screw

`{start}{diameter}-{lead}{turns}-FSW[-{thread length}-{total length}-{accuracy}]`, for example `R32-10B2-FSW-800-1000-0.018`. Source: HIWIN S99TE22-2009,
printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | R, 1R (both are a single start) | p.39, example of p.35 |
| diameter, lead, turns | the models of the FSW table, without the ten models of data/refused.csv that also stand on p.99 to p.117 | pp.58-60 |
| thread length | whole mm, from the nut length to the total length | p.39 |
| total length | whole mm, up to the longest shaft of the diameter and grade | p.36 Table 4.10 |
| accuracy | 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 | p.15 Table 4.2 |

Without the lengths the code is the nut alone; diameters 15 and 60 are offered only so. Refused: the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1,
C2, Q1) and every other start type.

## hiwin.ofsw.ball-screw

`{start}{diameter}-{lead}{turns}-OFSW[-{thread length}-{total length}-{accuracy}]`, for example `R32-10A1-OFSW-800-1000-0.018`. Source: HIWIN S99TE22-2009,
printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | R, 1R (both are a single start) | p.39, example of p.35 |
| diameter, lead, turns | the models of the OFSW table, without the eight models of data/refused.csv that also stand on p.129 to p.142 | pp.82-83 |
| thread length | whole mm, from the nut length to the total length | p.39 |
| total length | whole mm, up to the longest shaft of the diameter and grade | p.36 Table 4.10 |
| accuracy | 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 | p.15 Table 4.2 |

Without the lengths the code is the nut alone. Refused: the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1,
C2, Q1) and every other start type.

## hiwin.ofsi.ball-screw

`{start}{diameter}-{lead}{turns}-OFSI[-{thread length}-{total length}-{accuracy}]`, for example `R32-10T3-OFSI-800-1000-0.018`. Source: HIWIN S99TE22-2009,
printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | R, 1R (both are a single start) | p.39, example of p.35 |
| diameter, lead, turns | the models of the OFSI table | p.85 |
| thread length | whole mm, from the nut length to the total length | p.39 |
| total length | whole mm, up to the longest shaft of the diameter and grade | p.36 Table 4.10 |
| accuracy | 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 | p.15 Table 4.2 |

Without the lengths the code is the nut alone. Refused: the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1,
C2, Q1) and every other start type.

## hiwin.dfsv.ball-screw

`{start}{diameter}-{lead}{turns}-DFSV[-{thread length}-{total length}-{accuracy}]`, for example `2R32-32A2-DFSV-800-1000-0.018`. Source: HIWIN S99TE22-2009,
printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | 2R (double start, the D of DFSV) | p.39 |
| diameter, lead, turns | the models of the DFSV table | p.87 |
| thread length | whole mm, from the nut length to the total length | p.39 |
| total length | whole mm, up to the longest shaft of the diameter and grade | p.36 Table 4.10 |
| accuracy | 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 | p.15 Table 4.2 |

Without the lengths the code is the nut alone. Refused: the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1,
C2, Q1) and every other start type.

## hiwin.fsh.ball-screw

`{start}{diameter}-{lead}{turns}-FSH[-{thread length}-{total length}-{accuracy}]`, for example `R32-32S2-FSH-800-1000-0.018`. Source: HIWIN S99TE22-2009,
printed page numbers.

| Field | Allowed values | Source |
| --- | --- | --- |
| start | R, 1R (both are a single start) | p.39, example of p.35 |
| diameter, lead, turns | the models of the FSH table, without the five models of data/refused.csv | p.86 |
| thread length | whole mm, from the nut length to the total length | p.39 |
| total length | whole mm, up to the longest shaft of the diameter and grade | p.36 Table 4.10 |
| accuracy | 0.0035, 0.005, 0.006, 0.008, 0.012, 0.018, 0.023 | p.15 Table 4.2 |

Without the lengths the code is the nut alone. Refused: the options and note letters of p.39 (D, M, H, L, DIN, E2, R1, C1,
C2, Q1) and every other start type.

## misumi.spj.hollow-shaft

`{type}{D}-{L}[-M{thread}][-SC{n}][-DKC][-LKC]`, for example `SPJ20-350` or `SPTR30-730-M20-SC8`. Source: MISUMI FA catalog 2019 US, pp.276 and 277.

| Field | Values | Where |
| --- | --- | --- |
| type | SPJ (plain), SPJT (one end tapped), SPTR (tapped, wrench flats); prefix S (stainless), P (hard chrome), R (black chrome) | p.276 type table |
| D | 6, 8, 10, 12, 13, 16, 20, 25, 30, 35, 40, 50; stainless 8 to 30; R types 30 or less | p.276 size table |
| L | 1 mm steps in the printed range; stainless has its own maximum, R types at most 500 | p.276 size table |
| M | tapped types: the thread printed for D; T1 to T3 are refused (no printed depth); M x 2 at most L | p.276 size table |
| SC | SPTR types: 1 mm steps, SC + l1 at most L; D 25 or less also SC at least M x 2 | p.276 |
| DKC, LKC | tolerances only; LKC allows L in 0.1 mm steps; no DKC on S and R types | p.277 |

VC, WVC, WSC, RH and LH are refused as not modeled.

## misumi.ajltt.stopper-block

`{type}{M}-{H}`, for example `AJLTT5-15`; two-hole: `{type}{No}-{first hole}-{second hole}-H{H}`, for example `AJWM2-M8-MSA12-H30`.
Source: MISUMI FA catalog 2019 US, pp.1700 and 1701.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | parallel L: AJLTT, AJLTTM, AJLTTS (coarse), AJLSTT, AJLSTTM (fine); perpendicular L: AJLCTY, AJLCTYM; T: AJTN, AJTS; side counterbored: AJFN, AJFS (each also with M and S); two-hole: AJWB, AJWM, AJWS | pp.1700, 1701 |
| M | 3, 4, 5, 6, 8, 10, 12, 16, 20 | size tables |
| H | the printed selection of the type and M, 10 to 50 | size tables |
| No | 1, 2, 3 (two-hole) | p.1701 |
| first hole | M, MS or D and a size listed for the No.; 14 as MS only | p.1701 |
| second hole | MA, MSA or DA and a size listed for the No. | p.1701 |

Refused: a type, M or H the page does not print (the refusal names the printed list), the Bottom Mounting Type (AJLN, AJLS: no
drawing on the page), and a hole written for the other side.

## misumi.tbc.belt-clamp

`{type}-{belt}{width}`, for example `TBCS-XL025` or `TBCR-S8M300`. Source: MISUMI FA catalog 2019 US, pp.1450-1451.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | TBCS (rack and support plate), TBCR (short toothed plate) | pp.1450, 1451 |
| belt | TBCS MXL, XL, L, H, S2M, S3M, S5M, S8M, T5, T10; TBCR the same without MXL and S2M | the dimension tables |
| width | the three digits listed for that type and belt, for example XL 025, 031, 037, 050 | the dimension tables |

Refused: 2GT and 3GT (S2M and S3M are not interchangeable with them), P2M to P8M codes (the S_M code is named, since the page says
S_M fittings can be used with P_M belts) and any belt type or width not listed.

## misumi.mbwac.round-belt-pulley

`<type><P.D.>-<R>-P<bore>[-DC]` for a double groove round belt pulley, for example `MBWS30-1.6-P5`, and `<type><P.D.>-<R>[-DC]` for the idler, for
example `MBXS30-1.6`. Source: MISUMI FA catalog 2019 US, pp.1330-1331.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | MBWAC, MBWS (pulley); MBXAC, MBXS (idler) | type tables |
| R | 1.1, 1.6, 2.1, 2.6, 3.1, 4.1, 5.1 | size tables |
| P.D. | the pitch diameters listed for that R, for example 20, 30, 40, 45 for 1.6 | size tables |
| bore | pulley only: whole mm inside the range printed for the size | p.1330 size table |
| DC | outside cut to P.D. + 0.8, 1.2, 1.6 or 1.8; R 1.1, 1.6, 2.1 and 2.6 only | Alterations |

Refused: a size or bore that is not listed (with the printed list or range), DC on the larger radii, any other suffix, a bore on an idler, and the types
MBWA and MBXA, which only the alteration examples print (the answer names the MBWAC or MBXAC code).

## misumi.tbck.overpressure-clamp

`TBCK-{belt type}{belt nominal width}`, for example `TBCK-XL025`. Source: MISUMI FA catalog 2019 US, p.1448.

| Field | Allowed values | Source |
| --- | --- | --- |
| belt type | XL, L, H, S3M, S5M, S8M, MA3, MA5, MA8, T5, T10, AT5, AT10 | p.1448 table |
| belt nominal width | three digits, as printed for the belt type | p.1448 table |

Refused: any other belt type or width (the refusal names the printed list), and MA5100, MA5250, T10100 and T10200, whose printed numbers do not fit together.

## misumi.tbcf.configurable-rack

`TBCF-{belt type}{belt nominal width}-{holes}-{N|M}{screw}-L{L}-P{P}`, for example `TBCF-S5M250-4H-M4-L48-P31.5`. Source: MISUMI FA catalog 2019 US, p.1449.

| Field | Allowed values | Source |
| --- | --- | --- |
| belt type, belt nominal width | as printed; 15 belt types | p.1449 table |
| holes | 4H, 6H, 8H | p.1449 table |
| N, M | through holes, tapped holes | p.1449 table |
| screw | 3, 4, 5, as printed for the size | p.1449 table |
| L | whole millimeters in the printed range; with 8H a multiple of 3 | p.1449 table and note |
| P | steps of 0.5 mm in the printed range | p.1449 table |

Refused: values outside the ranges or the printed machining limits, the size L150 (its W is printed as 3.1 mm) and the alterations AC and BC.

## misumi.btg.belt-guide

`BTG{nominal}-{L}` or `BTGZ{nominal}-{L}-P{P}-H{H}-K{K}`, for example `BTG150-300` or `BTGZ200A-1200-P160-H8-K5`. Source: MISUMI FA catalog 2019 US, p.1446.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | BTG without holes, BTGZ with one row of counterbored holes | p.1446 |
| nominal | 100, 150, 150A, 200, 200A, 250, 250B, 300, 400, 500; 100 only for BTG | p.1446 size table and note |
| L | 200 to 1800 mm in 10 mm steps | p.1446 |
| P | 50 to 500 mm in 5 mm steps | p.1446 |
| H | 2 to 10 holes; P x (H - 1) + 16 mm must fit in L | p.1446 |
| K | 4, 5, 6 | p.1446 Details of Hole Dimensions |

Refused: every other value (the refusal names the printed list or range), hole fields on BTG, and BTGZ without them. A code that lacks one hyphen is
answered with the code it stands for: `BTG150300` with `BTG150-300`.

## misumi.cpf.set-screw-coupling

`CPF<D>-<d1>-<d2>` for a sleeved set screw coupling, for example `CPF20-10-10` or `CPF25-LDC7.6-RDC9.1`. Source: MISUMI FA catalog 2019 US, p.1120.

| Field | Allowed values | Source |
| --- | --- | --- |
| D | 16, 20, 25, 32 | p.1120 size table |
| d1, d2 | a bore the size table lists for D, written as printed, or `LDC<size>` / `RDC<size>` in 0.1 mm steps inside the printed range; d1 at most d2 | p.1120 size table and Alterations |

Refused: an unlisted D or bore (naming the printed list and, inside the range, the `LDC` or `RDC` spelling), d1 larger than d2 (with the
swapped code), `LDC` in the second place or `RDC` in the first, and the jaw and spider couplings `CPJLW` as not modeled. A missing hyphen is
answered with the code.

## misumi.gbn.belt-2gt

`GBN{L}-2GT-{W}`, for example `GBN188-2GT-60`. Source: MISUMI FA catalog 2019 US, p.1430 (High Torque Timing Belts, 2GT type).
The catalog prints the three fields of its part-number example (`GBN 200 2GT 60`); this generator joins them with hyphens.

| Field | Allowed values | Source |
| --- | --- | --- |
| L | the circumferential length in mm (also the belt number): only the 197 lengths printed for 2GT, 66 to 994 | p.1430 Type 2GT table |
| W | the width code: 40 (4 mm), 60 (6 mm) or 90 (9 mm) | p.1430 Belt Nom. Width |

Refused: any length or width code the page does not print (the refusal names the printed list) and the 3GT belts. Numbers are written as printed, without leading zeros.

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
sizes above M8 (M10 and up). Numbers are written as printed, without leading zeros.

## misumi.hfbcm.extrusion-screw

`{type}{M}-{L}[-SET1]`, for example `HFBCM4-6`, `HBCBM6-20`, `HCBM5-12` or `HFBCM5-10-SET1`. Source: MISUMI FA catalog 2019 US,
pp.2860-2861.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HFBCM, SHFBS, HFBMB (flat head), HBCBM, SBCB (button head), HCBM, SHCBM, HCBMB (truss head) | pp.2860-2861 |
| M | HFBCM 3 to 10, SHFBS 3 to 12, HFBMB 3 to 8; HBCBM 5, 6, 8; SBCB 4, 6, 8, 10, 12; HCBM and SHCBM 3 to 6; HCBMB 4, 5, 6 (metric coarse sizes) | the dimension tables |
| L | only the lengths marked as available for that type and size | the availability tables |
| SET1 | the 500-piece pack, only where the pack table has a dot | p.2861 |

L is the overall length for the flat heads and the length under the head for the others. Refused: any type, size, length or pack
the page does not mark as available, including HFBCM5-45 and HFBMB10-16. Numbers are written as printed, without leading zeros.

## misumi.brg.ball-bearing

`{type}{series}ZZ`, for example `B625ZZ`, `B682AZZ`, `BR148ZZ`, `FL695ZZ` or `MFL104ZZ`. Source: MISUMI FA catalog 2019 US,
pp.1028 (B, BR) and 1032 (FL, MFL).

| Field | Allowed values | Source |
| --- | --- | --- |
| type | B (double shielded), BR (double shielded, non-standard size), FL (double shielded with flange), MFL (the same, non-standard size) | pp.1028, 1032 |
| series | only the series the catalog prints for that type: the digits of the part number, with a trailing A where printed (B 682 to 638, BR 52 to 148, FL 682 to 6905, MFL 104, 105, 126, 148) | the Part Number tables |

`ZZ` is the double shield and is required. Refused: any series the catalog does not print for that type (the refusal names
the printed list), the stainless SB, SBR, SFL and SMFL, single shielded, rubber sealed and open types.

## misumi.bgb.bearing-housing

`{type}{bearing}{seal}-{h}[-{alteration}]` with one bearing and `{type}{bearing}{seal}-{T}-{h}[-{alteration}]` with two, for example
`BGBK6000ZZ-30`, `BGBW6000ZZ-25-30` or `BGLF6000ZZ-30-KKC`. Source: MISUMI FA catalog 2019 US, pp.1004 (BGBK, BGBF), 1005 (BGBW, BGBWF, BGBWT)
and 991 (BGLK, BGLF).

| Field | Allowed values | Source |
| --- | --- | --- |
| type | BGBK, BGBF, BGBW, BGLK and BGLF, each with B, nothing, A, SA or S; BGBWF with B or nothing; BGBWT with B, nothing or A | the type tables |
| bearing | 27 numbers, 623 to 6206, where the Available Types table has a dot for the type | the Available Types tables |
| seal | ZZ, VV or DD; VV not for 623, 624, 605 and 606 | the Part Number tables |
| T | BGBW and BGBWF: two listed values per bearing; BGBWT: whole mm in Range(1) or Range(2) | p.1005 |
| h | BGBK, BGBW and BGLK: listed values; the others: whole mm in the printed range | the Part Number tables |
| alteration | none, KKC (BGBF, BGBWF and BGLF types) or NA | Alterations |

Refused: KCC (the page does not show the edges), KKC on the h selectable and BGBWT types, two alterations on one code. Numbers are written as
printed, without leading zeros.

## misumi.bgc.bearing-housing

`{type}{d}` for the thrust types, for example `BGCSB20`, and `{type}{bearing}{seal}[-NA]` for the short double types, for example
`BGRE6000VV-NA`. Source: MISUMI FA catalog 2019 US, pp.970 (thrust) and 971 (short double bearings, retained).

| Field | Allowed values | Source |
| --- | --- | --- |
| type | thrust: BGCSB, BGCS, SBGCS, BGCTB, BGCT; short double: BGRE, BGSE, BGCE, each with B, nothing or a leading S | the type tables |
| d | 7, 9, 12, 14, 17, 20, 25, 30 (SBGCS: 7 to 14) | p.970 Available Types |
| bearing | 606, 608, 6900, 6000, 6901, 6001, 6902, 6002, 6903, 6003, 6904, 6004, 6005, 6006 (the S types: up to 6004) | p.971 |
| seal | ZZ, VV or DD; VV not for 606 | p.971 |
| alteration | none or NA (bearings and retaining ring not assembled; short double only) | p.971 Alterations |

Refused: any other d or bearing (the refusal names the printed list), a type with a dash in the Available Types table (with the type
that is offered), a short double code without its seal, and any other alteration.

## misumi.bnf.nut-bracket

`{type}{No.}-{H}`, for example `BNFB802S-20`. Source: MISUMI FA catalog 2019 US, p.810.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | BNFB, BNFM, BNFR (steel, three finishes), BNFA (aluminum) | p.810 type table |
| No. | 801X to 3210R, as the table lists them | p.810 size table |
| H | one of the numbers the H selection prints for the No. | p.810 size table |

The part number example shows no H; it is written after a hyphen. Refused: a missing H, an H the No. does not list (the refusal names the
list), another No., and No. 2505C (no printed L and l3).

## misumi.lmu.linear-bushing

`{type}{dr}`, for example `LMU8` or `LMUW8`. Source: MISUMI FA catalog 2019 US, p.375 (the right page of the 374-375 PDF).

| Field | Allowed values | Source |
| --- | --- | --- |
| type | LMU (single), LMUW (double) | p.375 |
| dr | shaft diameter in mm: 3, 4, 5, 6, 8, 10, 12, 13, 16, 20, 25, 30, 35, 40, 50 | the Single and Double tables |

Refused: any other shaft diameter (the refusal names the printed list), and every suffixed or flanged version (LMU-N, LMUF,
LMUR, LMUM, SLMU and the rest).

## misumi.gpa.timing-pulley

`GPA{teeth}GT2{belt}-{shape}-H{d}`, for example `GPA20GT2060-A-H5` or `GPA32GT2060-A-H8`. Source: MISUMI FA catalog 2019 US,
p.1340 (High Torque Timing Pulleys, 2GT Type).

| Field | Allowed values | Source |
| --- | --- | --- |
| teeth | 14, 15, 16, 18, 20, 21, 22, 24, 25, 26, 28, 30, 32, 34, 36, 38, 40, 44, 48, 50, 60 | the 2GT dimension table |
| belt | 040, 060, 090 (GT2040, GT2060, GT2090: 4, 6 and 9 mm belts) | Belt Nominal Width table |
| shape | A (B is read and refused as not modeled) | the shape drawings |
| d | the whole-millimeter bores of the A shape, H round hole selection list for that tooth count | the 2GT selection table |

Refused: any tooth count, belt or bore the page does not print (the refusal names the printed list), the B shape, and every other
bore specification (P, N, C, V, F, Y). Numbers are written as printed, without leading zeros.

## misumi.drcbw.idler-sprocket

`{type}{No.}-{teeth}`, for example `DRCBW50-20` or `DRCBW2040-23`. Source: MISUMI FA catalog 2019 US, pp.1527 and 1528.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | DRCBW (carbon steel), DRCSBW (stainless steel, only 35, 40 and 50) | pp.1527, 1528 |
| No. | chain number 35, 40, 50, 60; double pitch 2040, 2050, 2060 | pp.1527, 1528 |
| teeth | the numbers printed for the chain, 10 to 32 | pp.1527, 1528 |

Refused: any other pair (the refusal names the printed list) and DRCSBW with 60 or double pitch. `DRCBW5020` is answered with `DRCBW50-20`.

## misumi.clbs.bearing-spacer

`{type}{D}-{L}[-{alteration}]`, for example `CLBS19-25.4` or `CLBS19-25.4-LKC`. Source: MISUMI FA catalog 2019 US, pp.1064 and 1065.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | negative L tolerance: CLBS (aluminum alloy), CLBSB (carbon steel, black oxide), CLBSM (carbon steel, nickel plated), CLBSS (stainless steel); positive L tolerance: CLBT, CLBTB, CLBTM, CLBTS in the same order | p.1064 |
| D | 33 of the 34 printed sizes, 6 to 70; the letter A (19A, 24A, 26A, 32A, 37A, 42A, 47A, 52A) is part of the size and names the larger bore; D 70 not in stainless steel | p.1065 size table |
| L | 0.1 mm steps, inside the range printed for the size: from 1 or 3 to 50 or 100 mm; CLBSS and CLBTS 42A only to 25 mm | p.1065 size table |
| alteration | LKC with the negative tolerance types, UKC with the positive ones | p.1065 |

Refused: any D or L the page does not print (the refusal names the printed list or range), a size with a dash or an empty cell for the
material, and D 37, whose printed d 34 and Dh 32 contradict each other (not modeled).

## misumi.azf.counterbored-bumper

`{type}-D{D}-V{V}-H{H}-G{G}-L{L}[-{color}]`, for example `AZFS-D22-V5-H10-G10-L38-N`, and `{type}{No.}` for a collar, for example `AZC4A`. Source: MISUMI
FA catalog 2019 US, pp.2580 and 2581.

| Field | Allowed values | Source |
| --- | --- | --- |
| type (bumper) | AZFS, AZFH, AZFM, AZFL, AZFY, AZFHE, AZFME, AZFLE, AZFAN, AZAH, AZAM | p.2580 |
| type (bumper) | ZVULFH, ZVULFM (D up to 80, L up to 50 mm), AZEFH, AZEFM, AZFHH | p.2581 |
| D | whole mm: 8 to 80, and 85, 90, 95, 100 | pp.2580, 2581 size tables |
| V, L | whole mm inside the range printed for D: V from 2 or 5 to 10, 16, 25, 30 or 70; L from 6, 10 or 25 to 80, 150 or 200 | pp.2580, 2581 size tables |
| H | whole mm from 3 (D up to 30) or 5, less than L; at most 50 with V 2. The material under the counterbore, not its depth | pp.2580, 2581 |
| G | whole mm, 3 to 90, wider than V; at most D - 4 when L - H is 30 or less, else at most D - 6 | pp.2580, 2581 |
| color | N or B, required for AZFS, AZFH, AZFM, AZFL, AZFY, AZAH and AZAM; no other type takes one | p.2580 |
| type and No. (collar) | AZC, AZM, AZS with 3, 4, 4A, 5, 6, 8, 8A; AZC10 | p.2580 |

Refused: any size outside these ranges (the refusal names the printed range), a missing or an unneeded color letter (the refusal names the right code), AZM10
and AZS10.

## misumi.ecrk.rubber-foot

`{type}{No.}`, for example `ECRKC3225`. Source: MISUMI FA catalog 2019 US, p.1537.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | ECRKC (with collar), ECRK (with washer) | p.1537 |
| No. | ECRKC: 15, 20, 30, 3225, 3520; ECRK: 10, 15, 16, 18, 20, 24, 26, 30, 3225 | p.1537 tables |

Refused: any other number (the refusal names the printed list), and `ECRK3617`, whose domed outside is drawn without a size.

## misumi.clbu.bearing-spacer

`{type}{d}-{D}-{L}[-{alteration}]`, for example `CLBU10-17-33.5` or `CLBU10-17-26.3-LKC`. Source: MISUMI FA catalog 2019 US, pp.1064 and 1065.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | negative L tolerance: CLBU (aluminum alloy), CLBUB (carbon steel, black oxide), CLBUM (carbon steel, nickel plated), CLBUS (stainless steel); positive L tolerance: CLBP, CLBPB, CLBPM, CLBPS in the same order | p.1064 |
| d, D | the 49 printed pairs, d 3 to 50; 34 of them in aluminum alloy and in stainless steel | p.1064 size table |
| L | 0.1 mm steps, inside the range printed for the pair: from 1, 2 or 3 to 50 or 100 mm; CLBUS and CLBPS 25-31 only to 25 mm | p.1064 size table |
| alteration | LKC with the negative tolerance types, UKC with the positive ones | p.1065 |

Refused: any d, D or L the page does not print (the refusal names the printed list or range), and a size with a dash or an empty
cell for the material. The spacers for the outer ring are `misumi.clbs.bearing-spacer`.

## misumi.hajp.base-plate

`{type}{No.}`, for example `HAJP5` or `HAJPCS6060`. Source: MISUMI FA catalog 2019 US, pp.2920 and 2921.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | carbon steel: HAJP, HAJPC, HAJPD; 304 stainless steel: HAJPSS, HAJPCS, HAJPDS in the same order | p.2921 material table |
| No. | HAJP, HAJPSS, HAJPD and HAJPDS: 5, 6, 8; HAJPC and HAJPCS: also 2525, 54040, 5050, 6060, 8080, 9090 | p.2921 size table |

Refused: any other No. (the refusal names the printed list and, where there is one, the type that has it) and the complete leveling mount units `HAJPS` and
`HAJPSSS` of p.2920 (the refusal names the plate inside). `HAJP05`, `HAJP-SS5`, `HAJP8-45` and `HAJPC5040` are answered with the code they stand for.

## misumi.hsca.slot-cover

`{HSCZ|HSCM}{size}-{L}`, `{type}{size}-{color}[-{set}]`, `{HSCJ|HSCJF}{size}-{color}-{L}`, for example `HSCZ6-100`, `HSCA5-B`,
`HSCAS5-S-SET5` or `HSCJF5-R-500`. Source: MISUMI FA catalog 2019 US, pp.2902 to 2904.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HSCZ, HSCM (aluminum), HSCA, HSCAS (resin), HSCL, HSCLS (soft resin), HSCB (elastomer), HSCV (soft PVC), HSCJ, HSCJF (sponge) | pp.2902 to 2904 |
| size | HSCZ 6, 8, 845; HSCM, HSCB, HSCJ, HSCJF 5, 6, 8; the others 5, 6 | drawings and length tables |
| color | HSCA B, S, Y, R; HSCAS, HSCL, HSCLS, HSCV B, S; HSCB S; HSCJ, HSCJF B, R; none for the aluminum types | length tables |
| set | HSCA, HSCL: none or SET100; HSCAS, HSCLS: always SET5 | p.2903 set tables |
| L | HSCZ 50 to 2500, HSCM 50 to 4000, HSCJF 100 to 3000, 1 mm steps; HSCJ always 12 (meters) | length tables |

Refused: every size, color, set and length the page does not print, and with its own reason what is printed but not modeled: HSCZ5, HSCV8, sizes 8
and 845 of the resin types, HSCG, HSCK, HSCD, HSCWF, HSDP and their F types.

## misumi.anb.stopper-screw

`{type}{M}-{L}`, for example `ANB8-40`, `ANS6-60`, `HANS6-30`, `ANKB6-20`. Source: MISUMI FA catalog 2019 US, pp.1694 and 1695.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | hexagon socket ANB, ANBM, ANBH, ANBS, SANB, and with 1 mm steps ANFB, ANFBH, ANFBS, SANFB; wrench flats ANS, SANS; hexagon socket and flats at the tip HANS, SHANS; hexagon bolt ANH, SANH; knurled knob ANKSB, ANKSM, ANKSS: all fine thread | pp.1694, 1695 type tables |
| type, coarse thread | ANBN, ANBNM, ANBNH, ANBNS, SANBN, ANFBN, ANFBNH, ANFBNS, SANFBN; ANSN, SANSN; HANB, SHANB; ANHN, ANHNS, SANHN; ANKB, ANKM, ANKS | the same tables |
| M | 3, 4, 5, 6, 8, 10, 12, 16, 20; ANBM, ANBNM, ANHNS and the ANK types to 12; HANS and HANB types 4 to 12; ANH and SANH from 4 | L tables |
| L | the lengths printed for the type and size; the ANFB types 1 mm steps in the printed range. The length of a head or knob is not part of L | L tables |

Refused: any size or length the page does not print. The refusal names the printed list or range, the ANFB type where it has the length, and for
ANH3 and SANH3 the coarse type.

## misumi.sjk.leveling-screw

`{type}{M}-{L}`, for example `LVW12-20`; screw jacks `{type}{B}-{S}[-NR]`, for example `SJKS24-10-NR`; lock nuts `{type}{M}`, for example `LVN20`.
Source: MISUMI FA catalog 2019 US, pp.1714 and 1715.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | screw jacks SJKB, SJKN, SJKS; leveling screws LVW, LVFW (hexagon socket) and LVGB (wrench flats, washer); leveling bolts LVB, LVFB and LLVBB (thick head); lock nuts LVN. The last letter M (LVGM, LLVBM) is nickel plated, S (LVGS, LLVBS) stainless steel; the types without it are black oxide | pp.1714, 1715 type tables |
| B | screw jacks: 17, 19, 24, 27, the width across the flats | p.1714 |
| M | leveling screws 12, 16, 20, 24, 30; leveling bolts and lock nuts also 8 and 10; always fine thread, the pitch is not part of the code | size tables |
| S | 10, 20, 30 | p.1714 |
| L | LVW, LVG and LVB types: the lengths printed for the size; LVFW, LVFB and LLVB types: 1 mm steps in the printed range | size tables |
| NR | screw jacks only: six wrench holes in the nut | p.1714 |

Refused: any size or length the page does not print (the refusal names the printed list or range, and the length configurable type where it has
that length), a length on a lock nut, and LNV and LNVM, which only the head of the lock nut size table prints (the refusal names LVN and LVNM).

## misumi.rols.roller

`{type}{D}-{d}-{L}[-{alteration}]`, for example `ROKS20-8-30` or `ROUS20-8-30-UDC`. Source: MISUMI FA catalog 2019 US, pp.1142 and 1143.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | straight without a lining: ROLB, ROLM, ROLS, ROLA; straight with a lining: ROKS, ROKA, ROUS, ROUA, ROGS, ROGA, ROHS, ROHA, ROMS, ROMA, ROSS, ROSA, ROJA, ROTS, ROTA, RONA; crowned: ROCS, ROCA, ROCUS, ROCUA, ROCGS, ROCGA, ROCHS, ROCHA, ROCSS; L in 1 mm steps: ROFUS, ROFUA, ROFGA, ROFHS, ROFHA, ROFSS, ROFCUA (crowned) | p.1142 |
| D, d | the 29 printed pairs, D 20 to 80; D 60 and 80 not for ROSS, ROSA, ROJA, ROCSS, RONA and ROFSS | p.1142 size tables |
| L | the printed list for D, 15 to 100; for the types in 1 mm steps the printed range, such as 16 to 49 for D 20 | p.1142 size tables |
| alteration | MC (not with silicone rubber or NBR) or UDC (natural color urethane of Shore A90) | p.1143 |

Refused: any D, d or L the page does not print (the refusal names the printed list or range, and the code of the type that has the length), two alterations in one
code. The rollers that always have tapped holes are `misumi.rolsn.tapped-roller`.

## misumi.rolsn.tapped-roller

`{type}{D}-{d}-{L}[-{alteration}]`, for example `ROLAN30-8-30` or `ROUSN50-12-50-UDC`. Source: MISUMI FA catalog 2019 US, p.1144.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | straight: ROLSN, ROLAN, ROUSN, ROUAN, ROGSN, ROGAN, ROHSN, ROHAN; crowned: ROCSN, ROCAN, ROCUSN, ROCUAN | p.1144 type table |
| D, d | the 29 printed pairs, D 20 to 80 | p.1144 size table |
| L | the printed list for D, 15 to 100 | p.1144 size table |
| alteration | UDC, with ROUSN, ROUAN, ROCUSN and ROCUAN | p.1144 |

Refused: any D, d or L the page does not print (the refusal names the printed list), and MC, because these rollers already have the tapped holes. The rollers without them are
`misumi.rols.roller`.

## misumi.rorb.bearing-roller

`{type}{No.}-{L}[-{alteration}]`, for example `ROFRSS40-38` or `RORNS40-50-SB`. Source: MISUMI FA catalog 2019 US, pp.1148 and 1149.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | straight without a lining: RORB, RORM, RORS, RORA; straight with a lining: RORKS, RORKA, RORUS, RORUZ, RORUA, RORUP, RORGS, RORGA, RORHS, RORHA, RORSS, RORSA, RORJS, RORJA, RORWS, RORTS, RORTA, RORNS, RORNA; crowned: ROCRB, ROCRM, ROCRS, ROCRA, ROCRUS, ROCRUA, ROCRGS, ROCRGA, ROCRHS, ROCRSS; L in 1 mm steps: ROFRUS, ROFRUA, ROFRGA, ROFRHA, ROFRSS, ROFRTS | p.1148 |
| No. | 25, 30, 35A, 35, 40A, 40, 50A, 50; 20 only without a lining; no A sizes for RORUP | p.1148 size tables |
| L | the printed list for the No., 15 to 100; the A sizes up to 50; above 50 only No. 50 for the silicone rubber, heat resistant urethane, NBR and crowned types; for the types in 1 mm steps the printed range, such as 21 to 49 for No. 25 | p.1148 size tables, p.1149 availability tables |
| alteration | UDC (natural color urethane of Shore A90) or SB (not RORUZ) | p.1149 |

Refused: any No. or L the pages do not print (the refusal names the printed list or range, and the code of the type that has the length), two alterations in one code.

## misumi.rousp.press-fit-roller

`{type}{D}-{d}-{L}[-{alteration}]`, for example `ROUSP20-8-30` or `ROUSP20-8-30-UDC`. Source: MISUMI FA catalog 2019 US, p.1155.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | ROUSP, ROUAP (urethane), ROMAP (foam urethane), ROSAP (chloroprene rubber sponge) | p.1155 type table |
| D, d | the 20 printed pairs, D 20 to 50; ROSAP only D 25, 30 and 50 | p.1155 size table |
| L | the printed list for D, 15 to 50 | p.1155 size table |
| alteration | MC (not with ROSAP) or UDC (ROUSP and ROUAP) | p.1155 |

Refused: any D, d or L the page does not print (the refusal names the printed list), two alterations in one code.

## misumi.rorusp.bearing-roller

`{type}{D}-{L}[-{alteration}]`, for example `RORUSP25-30` or `RORUSP25-30-UDC`. Source: MISUMI FA catalog 2019 US, p.1156.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | RORUSP, RORUAP (urethane), RORMSP, RORMAP (foam urethane), RORSSP, RORSAP (chloroprene rubber sponge) | p.1156 type table |
| D | 25, 30, 35, 40 or 50; the bearing bore d follows from it | p.1156 size table |
| L | 20 (D 25 and 30), 25, 30, 40, 50 | p.1156 size table |
| alteration | UDC (RORUSP and RORUAP) or SB (not with the rubber sponge) | p.1156 |

Refused: any D or L the page does not print (the refusal names the printed list), two alterations in one code.

## misumi.ronus.set-screw-roller

`{type}{D}-{d}-{L}[-T{T}][-{alteration}]`, for example `RONSS20-8-30`, `ROEKUA50-15-80-T10` or `ROEKUS50-15-80-T10-UDC`. Source: MISUMI FA catalog 2019 US, p.1154.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | holes at both ends, lining 3 mm: RONUS, RONUA, RONGS, RONGA, RONHA, RONSS, RONSA, RONTS; T selectable, holes at one end: ROEKUS, ROEKUA, ROEKGS, ROEKGA, ROEKHA; at both ends: ROENUS, ROENUA, ROENGA, ROENHA | p.1154 type table |
| D, d | the printed pairs: 16 with D 20 to 50, or 15 with D 40 to 100 where T is selectable | p.1154 size tables |
| L | the length of the lining: the printed list for D, 15 to 100; or 10 mm steps, 30 to 50 (D 40) or 30 to 100 | p.1154 size tables |
| T | 5 (D 40) or 5 and 10; required for the types with selectable T, refused for the others | p.1154 |
| alteration | UDC, with RONUS, RONUA, ROEKUS, ROEKUA, ROENUS and ROENUA | p.1154 |

Refused: any D, d, L or T the page does not print (the refusal names the printed list), a missing T (the refusal names the codes with it).

## misumi.rolla.pipe-roller

`{type}{D}[-T{T}]-{d}-L{L}` or `-LC{LC}`, for example `ROLLA30-8-L100` or `ROLAU30-T3-8-LC253`. Source: MISUMI FA catalog 2019 US, p.1157.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | ROLLA (aluminum alloy), ROLLM (steel), ROLLS (stainless steel); with a urethane lining ROLAU, ROLAG | p.1157 type table |
| D, d | the 17 printed pairs, D 20 to 80; ROLLM and ROLLS only D 20 to 50 | p.1157 size table |
| T | 3, 5 or 10; required for ROLAU and ROLAG, refused for the others | p.1157 size table |
| L | 100, 150, 200 (D 20); 100 to 500 in 50 mm steps (D 30 to 80) | p.1157 size table |
| LC | whole mm, 50 to 499, shorter than the longest L of D | p.1157 alteration |

Refused: any D, d, T or L the page does not print (an L that is not listed is answered with the LC code), a missing T, a length without its letter (the refusal names the code with it).

## misumi.rorla.bearing-pipe-roller

`{type}{D}[-T{T}]-{d}-L{L}` or `-LC{LC}`, for example `RORLA50-20-L300` or `RORLAU30-T3-8A-LC253`. Source: MISUMI FA catalog 2019 US, pp.1158-1159.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | RORLA (aluminum alloy), RORLM (steel), RORLS (stainless steel); with a urethane lining RORLAK, RORLAU, RORLAG, RORLSU, RORLSG, RORLSH | p.1158 type table |
| D | 20 to 80 on aluminum pipes, 20 to 50 on steel and stainless steel; 35 only for RORLM and RORLS | p.1159 availability tables |
| d | the printed bores of D; 8A is the larger bearing of bore 8 for D 30, and 8 is not offered on steel and stainless steel there | p.1158 size table |
| T | 3, 5 or 10; required for the urethane types, refused for the others | p.1158 size table |
| L | 100, 150, 200 (D 20); 100 to 500 in 50 mm steps (D 30 to 80) | p.1158 size table |
| LC | whole mm, 50 to 490, shorter than the longest L of D | p.1159 alteration |

Refused: any D, d, T or L the pages do not print (an L that is not listed is answered with the LC code), a missing T, a length without its letter (the refusal names the code with it),
RORLAH and RORLA with D 35 (in the size table, but in no availability table).

## misumi.rorpos.plastic-roller

Straight `{type}{No.}-L{L}`, for example `RORPOS60-L75` or `RORPOS30-10-L30`; double flanged `{type}{No.}-D{D}-L{L}-E{E}-G{G}`, for example `RORPOWF80-D60-L90-E10-G10`. Source: MISUMI FA catalog
2019 US, pp.1152 and 1153.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | straight: RORPOS, RORPHS, RORPES, RORPJS, RORPSS, RORPQS, RORMCS; double flanged: RORPOWF, RORPHWF, RORPEWF, RORPJWF, RORMCWF | p.1152 |
| No. | straight: 20, 30, 30-10, 30-12, 40, 40-12, 40-15, 40-20, 50, 60, 80; double flanged: 40, 50, 60, 80 | p.1152 size tables |
| L | straight: 15 to 100 (No. 20), 20 to 50 (No. 30 and 40), 30 to 100 (No. 50 to 80); double flanged: 20 to 50 (No. 40), 40 to 100 | p.1152 size tables |
| D | double flanged only: 30 to 35, 35 to 45, 40 to 55, 40 to 75 for No. 40, 50, 60, 80 | p.1152 size table |
| E, G | double flanged only: 5 to 10 (No. 40 and 50), 5 to 20 (No. 60 and 80) | p.1152 size table |

All lengths in 1 mm steps. Refused: any No. or value outside the printed range, and a code without its letters (the refusal names the code with them).

## misumi.aroe.aluminum-roller

`{type}{D}-{L}-{d}-B{B}-P{P}`, for example `AROE30-100-24-B6-P22`. Source: MISUMI FA catalog 2019 US, p.1156.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | AROE (aluminum alloy, clear anodize) | p.1156 |
| D | 30, 40, 50, 60 | p.1156 size table |
| L | whole mm, 50 to 300 | p.1156 size table |
| d | whole mm, 19 to 55 and at most D - 5: the seat at both ends | p.1156 size table |
| B | whole mm, 4 to 15: the depth of each seat | p.1156 size table |
| P | whole mm, 15 to 53 and at most d - 2: the bore between the seats | p.1156 size table |

Refused: any value outside its printed range or limit; a code without the letters B and P (the refusal names the code with them).

## misumi.funt.fine-u-nut

`{type}{M}`, for example `FUNT10`. Source: MISUMI FA catalog 2019 US, p.1061.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | FUNT (1018 carbon steel), FUNTC (1045 carbon steel, thermal refined), FUNTS (304 stainless steel) | p.1061 material table |
| M | 8, 10, 12, 15, 17, 20, 25, 30, 35, 40, 45, 50, each in all three types; the pitch follows from M and is not part of the code | p.1061 size table |

Refused: any other M (the refusal names the printed list). `FUNTM10`, `FUNT08`, `FUNT-C-10` and `FUNT10X0.75` are answered with the code they stand for.

## misumi.pln.precision-lock-nut

`{type}{M}`, for example `PLNY8`. Source: MISUMI FA catalog 2019 US, p.1062.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | PLN (high-grade, end face perpendicularity 0.002 max), PLNY (standard, 0.005 max) | p.1062 type table |
| M | 8, 10, 12, 15, 17, 20, 25, 30, 35, 40, 45, 50, 55, 60, each in both types; the pitch follows from M and is not part of the code | p.1062 size table |

Refused: any other M (the refusal names the printed list). `PLNM20`, `PLNY08`, `PLN-Y8` and `PLN8X0.75` are answered with the code they stand for.

## misumi.afbd.idler

`{type}{W}-{D}` (one bearing in the middle), for example `AFBD9-20`, or `{type}{W}-{Nominal}` (a bearing on both sides), for example `AFBD11-15`.
Source: MISUMI FA catalog 2019 US, p.1428.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | no flange: AFBD (aluminum alloy), BFBD (carbon steel, black oxide), MFBD (carbon steel, nickel plated), SFBD (stainless steel); flanged: AFDF, BFDF, MFDF, SFDF in the same order | p.1428 type table |
| W | 9, 10, 11, 11.5, 14, 15, 16, 19, 22, 26, 27, 32, 37, 45, 49, 58, 59 | p.1428 size tables |
| D or Nominal | the 16 printed pairs with one bearing and the 24 with a bearing on both sides; 20W, 30W, 35W, 40W and 45W mark the second kind where W and D are the same in both | p.1428 size tables |

Refused: any W, D or Nominal the page does not print (the refusal names the printed list, and the right code when only the W at the end is too
much), a size with a dash for the type, a bearing on both sides in another type than AFBD and AFDF, and the resin idlers TPBSN and TPCFN (not
modeled). The B, M and S types come in nine sizes with one bearing: 9-25, 11-25, 11.5-25, 15-30, 16-40, 19-35, 19-45, 22-45 and 26-50.

## misumi.sdrch.small-idler

`SDRCH{No.}-{D}`, for example `SDRCH40-60`. Source: MISUMI FA catalog 2019 US, p.1528.

| Field | Allowed values | Source |
| --- | --- | --- |
| No. | chain number 35, 40, 50, 60 | p.1528 Small Idlers table |
| D | 35: 30, 40, 50; 40: 40, 50, 60; 50: 50, 60, 70; 60: 60, 70 | p.1528 Small Idlers table |

Refused: any other pair (the refusal names the printed list). `SDRCH4060` is answered with `SDRCH40-60`.

## misumi.bng.bearing-nut

`{type}{M}`, for example `BNR12`. Source: MISUMI FA catalog 2019 US, p.1063.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | square nuts: BNG, BNGC, BNGS (coarse thread), BNR, BNRC, BNRS (fine thread); hexagon nuts: BNCM, BNCMS (coarse thread), BNSC, BNSCC, BNSCS (fine thread). The last letter C is 1045 steel, S stainless steel | p.1063 |
| M | BNG types 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 30; BNR types 3, 4, 5, 6, 8, 10, 12, 15, 17, 20, 25, 30, 35, 40, 50; BNCM types 5, 6, 8, 10, 12, 16, 20, 24, 30; BNSC types 5 (not BNSCC), 6, 8, 10, 12, 15, 20, 25, 30 | p.1063 M x Pitch and Available Types columns |

Refused: a size with a dash for the type (the refusal names the code with the other thread), any other size (with the printed list), and the
clamping screw nuts of the page (BNB types, not modeled).

## misumi.lhbb.bushing-block

`{type}{dr}[L|G|H]`, for example `LHBBW12`, `LHBBL20H`. Source: MISUMI FA catalog 2019 US, p.400.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | LHBBW, LHBBWF, SLHBBW, SLHBBWF (double), LHBBS (medium long), LHBBL (long) | p.400 type table |
| dr | the shaft diameter in mm: double LHBBW 6, 8, 10, 12, 13, 16, 20, 25, 30, 35, 40, 50 and the other three 6 to 30; medium long 16, 20, 25, 30; long 10, 12, 13, 16, 20, 25, 30 | p.400 size table |
| grease | none, L, G or H | p.400 part number example |

Refused: dr 35, 40 and 50 of LHBBWF, SLHBBW and SLHBBWF (p.375 lists their bushings only up to dr 30), dr 5 (printed without a thread depth), any dr the page does not print for the type (the refusal names the printed list), and the
clamp-lever blocks LHSSC, LHSLC, LHSSWC and LHSLWC (p.401, not modeled). Sizes are written without leading zeros.

## misumi.brw.support-unit

`{type}{No.}[-SET]`, for example `C-BRW10`, `C-BRW10-SET`, `C-BUR15` or `BURM25`. Source: MISUMI FA catalog 2019 US, p.802 and pp.808-809.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | C-BRW (fixed side), C-BUR (support side), BUR, BURM, BURR (support side), BTR, BTRM (support side with a retaining ring inside) | pp.808-809, p.802 |
| No. | C-BRW: 6, 8S, 8, 10S, 10, 12; C-BUR: 6, 10, 12, 15, 20; BUR, BURM, BURR: 6, 10, 12, 15, 20, 25; BTR, BTRM: 6, 10, 12, 15, 20 | size tables |
| -SET | C-BRW only: the fixed unit and the support unit of the SET table | p.809 |

Refused: any other No. (the refusal names the printed list, or the near number), C-BRW15S, 15 and 20 (the printed pilot D is wider than the
flange or differs from the other tables of the same flange) and -SET on a support-side type.

## misumi.cbsw.support-unit

`{type}{No.}[-SET]`, for example `C-BSW15`, `C-BSW15-SET` or `C-BUN10`. Source: MISUMI FA catalog 2019 US, pp.804-805.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | C-BSW (square, fixed side), C-BUN (square, support side) | pp.804, 805 |
| No. | C-BSW: 6, 8S, 8, 10S, 10, 12, 15S, 15, 20; C-BUN: 6, 8, 10, 12, 15, 20 | size tables |
| -SET | C-BSW only, not with 8S and 8: the fixed unit and the support unit of the SET table | p.805 |

Refused: any other No. (the refusal names the near number or the printed list), -SET on C-BUN, a missing printed hyphen (with the code it
stands for), and C-BSW8S-SET and C-BSW8-SET, because the SET table pairs them with C-BUN6, whose bore axis is 4 mm lower.

## misumi.cfu.cam-follower

`{type}{d}-{D}`, for example `CFUR10-22`. Source: MISUMI FA catalog 2019 US, pp.1070 and 1071.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | crowned outer ring: CFUR, CFURS, CFURC (with seal), CFU, CFUS (without); flat: CFFR, CFFRS, CFFRC (with seal), CFR, CFRS (without) | p.1070 type tables |
| d-D | 5-13, 6-16, 8-19, 10-22, 10-26 | p.1070 size tables |

Refused: any other d or D (with the printed list), CFUC and CFRC (the low dust form is printed with a seal only), and d 12 and above,
which p.1071 changed to new part types (named in the refusal, not modeled).

## misumi.umbbr.mold-bearing

`{type}{d}-{D}`, for example `UMBBR25-65`. Source: MISUMI FA catalog 2019 US, pp.1170 and 1171.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | UMBBR, UMBWR (steel bearing, black or white urethane), SUMBBR (steel bearing, silicone rubber), UMSBR, UMSWR (stainless steel bearing, black or white urethane) | p.1170 type table |
| d-D | 3-12, 4-13, 4-16, 5-16, 5-20, 6-20, 6-28, 8-28, 8-30, 10-30, 10-40, 15-40, 15-45, 20-45, 20-55, 25-65; UMSBR and UMSWR only 4-13 to 8-30 | p.1170 size tables, p.1171 table of available types |

Refused: any other d or D (with the printed list), and a stainless steel type in a size with a dash (with the steel bearing code named).
`UMBBR2565` and `UMBBR25X65` are answered with `UMBBR25-65`.

## misumi.hinge.leaf-hinge

`{type}{No.}`, for example `SHPSNA6`, `HHPNL6`, `HHPNRK-B8-45` or `HHPNDLK845-5`. Source: MISUMI FA catalog 2019 US, pp.2940 and 2941.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SHPSNA, SHHPSZ (no hand); left-hand HHPNL, HHPNLK, HHPNLK-B, HHPNLK-S, HHPNDLK; right-hand HHPNR, HHPNRK, HHPNRK-B, HHPNRK-S, HHPNDRK | the type tables |
| No. | SHPSNA, HHPNL, HHPNR: 5, 6, 8; SHHPSZ: 6, 8, 8-45; HHPNLK, HHPNRK with -B and -S: 5-25, 6, 8, 8-45; HHPNDLK, HHPNDRK: 6-5, 8-5, 845-5, 8-6, 845-6 | the size tables |

Left-hand: seen from the front with the pin pointing up, the left half carries the pin. Refused: any No. the page does not print for the type
(the refusal names the printed list, the type that has the size, or the code with the hyphen in its place), and the alterations -SET and -SST
(screws and nuts are not modeled; the refusal names the hinge alone).

## misumi.mts.lead-screw

`{type}{D}-{L}-F{F}-R{R}-T{T}-Q{Q}-S{S}-E{E}`, with `-X{X}` on the A types, for example `MTSRK16-456-F37-R10-T20-Q12-S10-E9`; on the B types
`{type}{D}-{L}-F{F}-E{E}-G{G}-V{V}-S{S}-R{R}-X{X}`, for example `MTSBWKB20-582-F10-E10-G15-V12-S25-R15-X200`. Source: MISUMI FA catalog 2019 US,
pp.826 and 827.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | right-hand MTSRK, MTSBRK, RMTSRK, MTSTRK; left-hand MTSLK, MTSBLK, RMTSLK, MTSTLK; both hands MTSWKA/B, MTSBWKA/B, RMTSWKA/B, precision MTSYKA/B, MTSBYKA/B | p.826 type table |
| D | 12, 14, 16, 18, 20, 22, 25, 28, 32, 36, 40, 50; fewer for the RMTS, MTST and Y types | p.826 size tables and notes |
| L | whole mm, overall; 80 to 1000 (D 12, 14), 100 to 1200 (16), 150 to 1200 (18 to 28), 200 to 1200 (32 to 50); RMTS types to 1000 | p.826 size tables |
| R, Q, V | the step diameters printed for D | p.826 size tables |
| E | whole mm, Q/2 to Q - 1 (V on the B types) | p.826 size tables |
| F, G, T, S | whole mm, 2 to 5 x the diameter of the same step; one-thread types 7 x below 10 mm | p.826 size tables |
| X | whole mm, 50 to 460 (D 12, 14) or 560 less F and G; precision types 485 or 585 | p.826 size table |

Refused: values the page does not print (the refusal names the list or the range), a code that leaves no thread, the types without A or B, and
every alteration of p.827 (printed, not modeled).

## misumi.bssc.ball-screw

`BSSC{No}-{L}` or `BSSCK{No}-{L}-F{F}-P{P}`, for example `BSSC1004-200` or `BSSCK0802-200-F10-P4.5`. Source: MISUMI FA catalog 2019 US, pp.770
and 771.

| Field | Allowed values | Source |
| --- | --- | --- |
| No. | shaft diameter and lead, two digits each: BSSC 0802, 1004; BSSCK 0802 | p.770 size table |
| L | whole mm, overall; 100 to 400 (0802), 150 to 600 (1004) | p.770 size table |
| F | BSSCK only: whole mm, 8 to 13, at most 3 x P; fixed for BSSC at 7.5 (0802) and 10 (1004) | p.770 size table and note |
| P | BSSCK only: 4, 4.5; fixed for BSSC at 4.5 (0802) and 6 (1004) | p.770 size table |

Refused: every BSSCK1004 code (the page prints F 150 to 600 and F at most 3 x P for it; the refusal names the BSSC1004 code), F and P on a BSSC
code, any other size, and the alterations of p.771 (NC, RLC, RNC, FC, SZC, KC, KLC, SC, SWC, SGC, TAS), printed but not modeled.

## misumi.sseb.miniature-guide

`{type}{H}[{grease}]-{L}[-{alteration}]`, for example `SSEB10-275`, `SSE2BSL16-450-MC` or `SSEBM10-275-B3`. Source: MISUMI FA catalog 2019 US,
newest files of pp.614 and 615 (standard blocks), 610 and 611 (short), 618 and 619 (wide), and 608.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SSEB (standard), SSEBS (short), SSEBM (wide): 1 block; SSE2B, SSE2BS, SSE2BM: 2 blocks; each also with L (rail cut to length), and then Z (standard grade, slight clearance) or, for the standard blocks, V (precision grade) | pp.614, 610, 618 |
| H | standard 6 (high grade only), 8, 10, 13, 16, 20; short 8, 10, 13, 16; wide 8, 10, 13, 16, 20 | pp.614, 610, 618 |
| grease | L or G | pp.608, 615, 611, 619 |
| L | whole mm inside the range printed for the block, H and the number of blocks; the types without L in steps of the hole pitch F, the types with L in 1 mm steps as listed on p.608 | pp.608, 610, 611, 614, 615, 618, 619 |
| alteration | MC (tapped rail holes); LLC, RLC (rail end cut: H 10, 13, 16, not for the types cut to length, L 35 of H 10 and L 45 of H 13); B3, B4 (3 or 4 blocks on a 1-block type, B4 from H 8) | pp.615, 611, 619 |

Refused: more than one alteration, the lubrication unit `-MX` before H (no block length with it is printed), WC (two matched rails), the plated RSEB
types, and the carbon steel SEB, SEBS and SEBM types, which the newest files no longer print. The refusal names the code that is offered.

## misumi.sselb.miniature-guide

`{type}[-MX]{H}[{grease}]-{L}[-{alteration}]`, for example `SSELB10-275`, `SSEL2BL16-450-MC` or `SSELB10L-75`. Source: MISUMI FA catalog 2019 US,
pp.620 and 621 (newest file, January 2020), 608 and 609.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SSELB (1 block), SSEL2B (2 blocks), SSELBL and SSEL2BL (the same, rail cut to length); each also with V (precision grade) or Z (standard grade, slight clearance) | p.620 |
| MX | lubrication unit, H 10 to 20 | p.620 |
| H | 6 (high grade only), 8, 10, 13, 16, 20 | p.620 |
| grease | L or G, not with MX | pp.608, 621 |
| L | whole mm inside the range printed for H and the number of blocks; SSELB and SSEL2B types in steps of the hole pitch F, SSELBL and SSEL2BL types in 1 mm steps as listed on p.608 | pp.608, 620, 621 |
| alteration | MC (tapped rail holes); LLC, RLC (rail end cut: H 10, 13, 16, not for the types cut to length); B3, B4 (3 or 4 blocks on a 1-block type, B4 from H 10) | p.621 |

Refused: more than one alteration, WC (two matched rails), the plated RSELB types, and the carbon steel SELB types, which the newest file of p.620
no longer prints. The refusal names the stainless steel code with the same dimensions.

## misumi.fws.metal-washer

`{type}-D{D}-V{V}-T{T}[-{alteration}[-{alteration}]]`, for example `FWSSC-D71-V50.0-T10.0`. Source: MISUMI FA catalog 2019 US, pp.2310 and 2311.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | FWS, FWSSC, FWSSB, FWSSM, FWSSR, FWSA, FWSSA, FWSSAB, FWSBB, FWSSS, FWSSSR, FWSUS (standard); FWAS, FWASC, FWASB, FWASM, FWASR, FWSAA, FWASA, FWASS, FWASSR, FWASU (precision) | p.2310 type table |
| D | 4-20 in 0.5 steps, 21-100 in 1 mm steps; a smaller top for the 316, aluminum and 304 precision types | pp.2310, 2311 |
| V | 0, 2, 2.6, 3-90 in 0.5 steps; standard grade inside the D/V machining conditions, precision grade under D | pp.2310, 2311 |
| T | 1-10 in 0.1 steps; 5-10 above D 60; at least 2 for aluminum, 316 stainless and brass | pp.2310, 2311 |
| alteration | KC, SC, WSC, VKC, DKC, HKC, CC, WCC, CV, WCV, WVE with their printed conditions; two when one is VKC, DKC or HKC | p.2311 |

Refused: any value outside the lists or conditions (with the printed limit), FWSAA above D 60 (the footnote prints it as FWASSA), CC/WCC
with CV/WCV, VKC with WVE, DKC with HKC, and two shape alterations (not modeled).

## misumi.uwasn.round-bar-handle

`{type}{L}`, for example `UWASN110`. Source: MISUMI FA catalog 2019 US, pp.3240 and 3241.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | UGFN (rubber, M4 in the legs); UWASN, UWASNB, UWANSS (mounting tabs); UWANG, UWANSG (turnable pedestals, M5); USAST, USASTS (oval grip, mounting tabs) | pp.3240, 3241 type tables |
| L | UGFN 40, 53, 70; tab types 110, 120, 125, 160, 200, 250; pedestal types 80, 100, 110, 120, 125, 160, 200, 250; oval grip types as the tab types | pp.3240, 3241 size tables |

Refused: any other L (with the printed list), and UWASNSS or UWANGS, which the page prints as UWANSS and UWANSG (named in the refusal).
UPFN, HHDS and TSPF on the same pages are not offered. USASTSS, which the page prints as USASTS, is refused by name.

## misumi.dclb.stepped-spacer

`{type}-D{D}-V{V}-H{H}-T{T}-L{L}` (DCLB, DCLM, DCLS, MCLB, MCLM, MCLS) and `{type}-D{D}-V{V}-L{L}` (DWSSB, DWSSM, DWSSS,
DWSSKB, DWSSKM), for example `DCLS-D25.5-V12.5-H33.5-T10.7-L40.2` or `DWSSS-D35.5-V12.5-L58.4`. Source: MISUMI FA catalog 2019 US,
pp.2322 and 2323.

| Field | Allowed values | Source |
| --- | --- | --- |
| D | 0.5 mm steps: 5 to 50 (stepped), 4 to 50 (grinding), DWSSKB and DWSSKM to 30 | tables |
| V | stepped: 0.5 mm steps inside the range of the D row and at most D - 2, 4 or 6; grinding: 0, 2, 2.6, or 0.5 mm steps from 3 | tables |
| H | 0.5 mm steps inside the range of the D row and from D + 2 to D + 6 or D + 10 | p.2323 |
| T | 1 to 20 in 0.1 mm steps | p.2323 |
| L | 0.1 mm steps: 1 to 50 (stepped), 1 to 50 or 100 (grinding), DWSSS from 2 | tables |

Refused besides: stepped L + T over V x 8; grinding L over V x 8 (not applied to V 0) and D - V under the printed value for L.

## misumi.cbbt.cover-screw

`CBBT{M}-{L}`, for example `CBBT5-20`; every other type `{type}{M}-{thread length}-{L}`, for example `GUTBG5-3-16` or `FRNCS6-8-20`. Source:
MISUMI FA catalog 2019 US, pp.2400 and 2401.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | CBBT, FCBBS (button head), FGUTM, FGUTS (hexagon socket head), FRNCS (knurled), GUTBG (extra low head), GUTBT (low head) | pp.2400, 2401 |
| M | 3, 4, 5, 6, 8 | the size tables |
| thread length | GUTBG, GUTBT: the printed ones of the size, 2 to 10 mm (3.5 for M3); FCBBS, FGUTM, FGUTS, FRNCS: 1 mm steps in the printed range, at most L; CBBT: fixed per size, not in the code | the size tables |
| L | CBBT, GUTBG, GUTBT: the lengths printed for the size and thread length; the others: 1 mm steps in the printed range | the size tables |

L is measured from the seat under the head to the tip; for FRNCS from the face of its 2 mm collar. Refused: any size or length the page does
not print, with the printed list or range and the near code (`GUTBG5-16-3`: did you mean `GUTBG5-3-16`; `CBBT5-6-20`: did you mean `CBBT5-20`).

## misumi.jln.lock-nut

`{type}{No.}`, for example `JLN25` or `JLNS10`. Source: MISUMI FA catalog 2019 US, p.1060.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | JLN (steel), JLNS (stainless steel) | p.1060 type table |
| No. | 10, 12, 15, 17, 20, 25, 30, 35, 40, 45, 50: the thread size in mm | p.1060 size table |

Refused: any No. the page does not print (the refusal names the printed list), and the sets with the tooth lock washer, JLNK and JLNSK (not
modeled; the refusal names the nut alone).

## misumi.mts.lead-screw-nut

`{type}{d}`, for example `MTSPFR20` or `MTSQR32`. Source: MISUMI FA catalog 2019 US, pp.836 and 837.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | MTSPFR, MTSPFL, MTSPNR, MTSQR, MTRFR, MTXFR; the hand is the last letter | pp.836, 837 headings |
| d | the screw size in mm, per type: the sizes of its dimension table (MTSPFL and MTSPNR from 14) | the dimension tables |

Refused: MTSER (S is labeled and has no printed value), MTBLR (anti-backlash, not modeled), MTSFR (the page lists MTRFR), left-hand
spellings the page does not list, and any d without a row (the refusal names the printed list).

## misumi.mtsfr.flanged-nut

`{type}{d}`, for example `MTSGR16` or `MTSCR32`. Source: MISUMI FA catalog 2019 US, pp.834 and 835.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | MTSNR, MTSNL, MTSGR, MTSGL, MTSCR; the hand is the last letter | p.834 headings |
| d | the screw size in mm, per type: the sizes of its dimension table (MTSNL from 10) | p.835 tables |

Refused: MTSFR and MTSFL (their table prints no pilot diameter D; the refusal names the MTRFR code where there is one), MTSCL and MTSNL8
(right-hand only), and any d without a row (the refusal names the printed list).

## misumi.sntrc.nut

`{type}{M}`, `{type}{M}-{L}` (NTFL, NTFLS) or `{type}{M}-{D}-{T}` (FRNT, FRNTS), for example `SNTRC5`, `NTFL6-10` or `FRNT8-30-10`. Source:
MISUMI FA catalog 2019 US, pp.2430 and 2431.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SNTRC, SNTRCS, PACK-SNTRC, PACK-SNTRCS, FNT, NT, SNT, NTFL, NTFLS, FRNT, FRNTS (p.2430); FRNUT, FRSNUT, RBNT, RNSB, RNSM, RNLB, RNLM, CRNT, CRNTS, SCRNT, SCRNTS (p.2431) | type tables |
| M | the sizes printed for the type; CRNTS, SCRNT and SCRNTS only 10, 12 and 16 | size tables |
| L | NTFL and NTFLS: 1 mm steps inside the range printed for M | configurable length table |
| D, T | FRNT and FRNTS: the one D and the two T printed for M | knurled table |

Refused: any size, length, D or T the pages do not print (the refusal names the printed values). A missing hyphen is answered with the code.

## misumi.shsp.bottom-mount-support

`{type}{D}-{H}` or, with the altered mounting height, `{type}{D}-HC{height}`, for example `SHSPB10-25`, `SHSPBN16-30`, `SHSWB8-30` or
`SHSPB25-HC31.5`. Source: MISUMI FA catalog 2019 US, pp.320 (split) and 321 (side slit).

| Field | Allowed values | Source |
| --- | --- | --- |
| type | split: SHSPB, SHSPM, SHSPS, SHSPA, SHSPK; split, wide: SHSPBN, SHSPMN, SHSPSN; side slit: SHSWB, SHSWM, SHSWS, SHSWA | pp.320, 321 |
| D | 8, 10, 12, 13, 15, 16, 18, 20, 25, 30, 35, 40; the wide type without 8, 13 and 18 | the size tables |
| H | the heights printed for D: 25, 30 up to D 13; 25, 30, 40 for D 15 and 16; 30, 40, 50 for D 18 to 25; 40, 50, 60 from D 30 | the size tables |
| HC | 0.1 mm steps, more than the lowest and less than the highest H of D; not for the wide type | Part Number Alterations |

Refused: any D or H the page does not print (the refusal names the printed list and, inside the HC range, the HC code), HC at or outside the ends
of its range, HC on the wide type, and types the page does not print, such as SHSPAN or SHSWK (the refusal names the nearest type).

## misumi.cltbd.stand-bracket

`{type}{D}`, for example `CLTBD20`, `CLPMD30`, `CLNA20`, `CLCNM50` or `CLHB10`. Source: MISUMI FA catalog 2019 US, pp.2250 (cast, cast with dowel
holes, slotted) and 2251 (compact, block).

| Field | Allowed values | Source |
| --- | --- | --- |
| type | cast: CLTBD, CLTMD; with dowel holes: CLPBD, CLPMD; slotted: CLNB, CLNM, CLNA, CLNS; compact: CLCB, CLCNM, CLCBM, CLCAM, CLCS; block: CLHB, CLHNM, CLHBM, CLHAM, CLHS | pp.2250, 2251 |
| D | 20, 25, 30, 35, 40, 50; CLPBD, CLPMD and CLCS up to 30; CLNB 20, 25, 30, 40; CLNA 20, 25, 50; CLNS 20, 25; CLHB and CLHNM 10, 12, 15; the other block types 10, 12, 15, 20, 25, 30 | the size tables, their type column and the notes |

Refused: any D the pages do not offer for the type (the refusal names the types that have it), CLHB20 (the example and the note of p.2251 contradict
each other), and types the pages do not print, such as CLNNM or CLCM (the refusal names the nearest type).

## misumi.shqb.side-mount-support

`{type}{D}-{H}` or, with the altered mounting height, `{type}{D}-HC{height}`, for example `SHQM16-25`, `SHYS12-30`, `SHUA10-25` or
`SHZM16-HC35.6`. Source: MISUMI FA catalog 2019 US, pp.322 (standard, with slit) and 323 (side slit, split).

| Field | Allowed values | Source |
| --- | --- | --- |
| type | standard: SHQB, SHQM; with slit: SHYB, SHYM, SHYS, SHYA; side slit: SHUB, SHUM, SHUS, SHUA; split: SHZB, SHZM, SHZS, SHZA | pp.322, 323 |
| D | 8, 10, 12, 13, 15, 16, 18, 20, 25, 30, 35, 40 | the size tables |
| H | the heights printed for that D in the table of that shape; the lists differ between the four tables | the size tables |
| HC | 0.1 mm steps, more than the lowest and less than the highest H of D | Part Number Alterations |

Refused: any D or H the page does not print (the refusal names the printed list and, inside the HC range, the HC code), HC at or outside the ends
of its range, and types the page does not print, such as SHQS or SHUK (the refusal names the nearest type).

## skf.ge.radial-bearing

`GE{d}{suffix}`, for example `GE5E`, `GE15ES`, `GE6C` or `GE35CJ2`: SKF's designation with the spaces dropped (`GE 5 E` is read too). Source: SKF
catalog "Spherical plain bearings and rod ends", printed pp.104 (GE .. E, GE .. ES) and 132 (GE .. C, GE .. CJ2).

| Field | Allowed values | Source |
| --- | --- | --- |
| d | the bore in mm, only the sizes the catalog prints for the suffix: E 4, 5, 6, 8, 10, 12; ES 15, 17, 20, 25, 30, 35, 40; C 4, 6, 8, 10, 12, 15, 17, 20, 25, 30; CJ2 35, 40, 45, 50, 60 | the product tables |
| suffix | E and ES (steel/steel), C and CJ2 (maintenance-free, steel/PTFE sintered bronze) | pp.104, 132 |

Refused as not modeled, with the page: GE .. ES above d 40, ES-2RS, ES-2LS, ESL and the heavy-duty GEH designations (pp.104, 106,
108, 132). Sizes are written without leading zeros.

Refused: any size the catalog does not print for that suffix (the refusal names the printed list), including `GE5C`, the heavy-duty
GEH series and the sealed versions.

## skf.dgbb.ball-bearing

`{series}{bore}[-{suffix}]`, SKF's designation with or without its blanks, for example `6205`, `6205-2Z`, `6006-2RS1`, `62/28`,
`6203ETN9`. Source: SKF catalog "Rolling bearings" (2018), product table 1.1.

| Field | Allowed values | Source |
| --- | --- | --- |
| series | 60, 62, 63 | series 60 pp.260-307; series 62 pp.260-303; series 63 pp.260-301 |
| bore | the size number as printed (with a slash where SKF prints one, `62/22-2RS1`), only the sizes of the table | the product table |
| suffix | 2RS1, 2Z, ETN9, M, MA, MB, only where the table prints it for that size | the product table |

Refused: every designation the table does not print; the refusal lists what is printed in that size. Printed designations that are
not made are refused with their page and the reason. Clearance, tolerance, grease and heat treatment suffixes (C3, P6, MT33, S1
...) do not change the drawn shape and are refused: the tables print the designation without them.

## skf.thin.ball-bearing

`{series}{bore}[-{suffix}]`, SKF's designation with or without its blanks, for example `61804`, `61804-2RS1`, `61902-2Z`,
`618/500MA`. Source: SKF catalog "Rolling bearings" (2018), product table 1.1.

| Field | Allowed values | Source |
| --- | --- | --- |
| series | 618, 619 | series 618 pp.260-307; series 619 pp.260-307 |
| bore | the size number as printed (with a slash where SKF prints one, `618/4`), only the sizes of the table | the product table |
| suffix | 2Z, 2RS1, 2RZ, MA, MB, TN, only where the table prints it for that size | the product table |

Refused: every designation the table does not print; the refusal lists what is printed in that size. Printed designations that are
not made are refused with their page and the reason. Clearance, tolerance, grease and heat treatment suffixes (C3, P6, MT33, S1
...) do not change the drawn shape and are refused: the tables print the designation without them.

## skf.acbb.ball-bearing

`{series}{bore}[-{suffix}]`, SKF's designation with or without its blanks, for example `7205BEP`, `7205BECBP`, `7205BE-2RZP`,
`7324BCBM`. Source: SKF catalog "Rolling bearings" (2018), product table 3.1.

| Field | Allowed values | Source |
| --- | --- | --- |
| series | 72, 73 | series 72 pp.406-423; series 73 pp.406-423 |
| bore | the size number as printed, only the sizes of the table | the product table |
| suffix | BEP, BECBP, BE2RZP, ACCBM, BECBM, BEY, BECBPH, BECBY, BEGAPH, BEM, DECBM, BM, BCBM, only where the table prints it for that size | the product table |

Refused: every designation the table does not print; the refusal lists what is printed in that size. Clearance, tolerance, grease
and heat treatment suffixes (C3, P6, MT33, S1 ...) do not change the drawn shape and are refused: the tables print the designation
without them.

## skf.thrust.ball-bearing

`{series}{bore}[-{suffix}]`, SKF's designation with or without its blanks, for example `51105`, `51205`, `51230M`, `511/500F`.
Source: SKF catalog "Rolling bearings" (2018), product table 5.1.

| Field | Allowed values | Source |
| --- | --- | --- |
| series | 511, 512 | series 511 pp.472-481; series 512 pp.472-481 |
| bore | the size number as printed (with a slash where SKF prints one, `511/500F`), only the sizes of the table | the product table |
| suffix | M, F, only where the table prints it for that size | the product table |

Refused: every designation the table does not print; the refusal lists what is printed in that size. Clearance, tolerance, grease
and heat treatment suffixes (P5, P6 ...) do not change the drawn shape and are refused: the tables print the designation without
them.

## skf.nu.roller-bearing

`NU{series}{bore}[-{suffix}]`, SKF's designation with or without its blanks, for example `NU205ECP`, `NU310ECML`, `NU248MA`,
`NU205ECPHA`. Source: SKF catalog "Rolling bearings" (2018), product table 6.1.

| Field | Allowed values | Source |
| --- | --- | --- |
| series | NU 2, NU 3 | series NU 2 pp.516-545; series NU 3 pp.516-543 |
| bore | the size number as printed, only the sizes of the table | the product table |
| suffix | ECP, ECPHA, ECML, ECJ, ECPH, ECM, M, MA, ECMA, only where the table prints it for that size | the product table |

Refused: every designation the table does not print; the refusal lists what is printed in that size. Printed designations that are
not made are refused with their page and the reason. Clearance, tolerance, grease and heat treatment suffixes (C3, P6, S1 ...) do
not change the drawn shape and are refused: the tables print the designation without them.

## skf.na.needle-bearing

`NA{series}{bore}[-{suffix}]`, SKF's designation with or without its blanks, for example `NA4905`, `NA4905.2RS`, `NA49/22`,
`NA4913`. Source: SKF catalog "Rolling bearings" (2018), product table 7.4.

| Field | Allowed values | Source |
| --- | --- | --- |
| series | NA 49 | series NA 49 pp.636-645 |
| bore | the size number as printed (with a slash where SKF prints one, `NA49/22`), only the sizes of the table | the product table |
| suffix | 2RS, only where the table prints it for that size | the product table |

Refused: every designation the table does not print; the refusal lists what is printed in that size. Clearance, tolerance, grease
and heat treatment suffixes (C3, P6, S1 ...) do not change the drawn shape and are refused: the tables print the designation
without them.

## misumi.sbpp.set-screw

`{type}{M}-{L}` for a screw, `{type}{M}` for a crush pad, for example `SBPP10-50`, `CBPP3-10` or `SEPN5`. Source: MISUMI FA catalog
2019 US, p.2410.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | set screws SBPP, SBCP, SBCT and stainless SBPPS, SBCPS, SBCTS; cap set screws CBPP, CBCP, CBPPS, CBCPS; pads SEPN, SEPNS, PACK-SEPN, PACK-SEPNS | p.2410 |
| M | set screws 3 to 12 (SBCT and SBCTS from 5); cap set screws 3 to 8; pads 3 to 12 (SEPNS 3 to 6) | p.2410 |
| L | the listed lengths of the size; those in parentheses for SBPP and SBCP only | p.2410 |

Refused: any M or L the page does not list for the type (the refusal names the printed list). A missing hyphen is answered with the code.

## misumi.rsm.clamping-screw

`{type}{M}-{L}`, for example `RSM4-10.5`, `FSMB6-16` or `BALTAR6-30`. Source: MISUMI FA catalog 2019 US, pp.1716 and 1717.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | ball RSM, RSU; angle FSM, FSU; non-reverse FSMB, FSUB; serration FSMG, FSUG; long-lock BALTAR, SALTAR (SR head), BALTAN (flat head) | pp.1716, 1717 |
| M | RSM, RSU 3 to 16; FSM 4 to 16; FSU 4 to 12; FSMB, FSUB, FSMG, FSUG 6 to 16; long-lock 6, 8, 10 | pp.1716, 1717 |
| L | the listed lengths of the type and size, written as printed (`8.6`, not `8.60`) | pp.1716, 1717 |

Refused: any M or L the page does not list for the type (the refusal names the printed list and a type beside it that has that M and L, for
example SALTAR6-20 for BALTAR6-20). A missing hyphen is answered with the code.

## misumi.wgh.work-guide

`{type}-{A}-{H}-{T}`, for example `WGHJ-40-10-20`, `WGDLJ-20-10-3` or `WGDM-30-10-10`. Source: MISUMI FA catalog 2019 US, pp.1724 and 1725.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | straight WGHB, WGHM, WGHHB, WGHHM, WGHA, WGHS, WGHJ, WGHN, WGHNE, WGHPT and compact WGHBC, WGHMC, WGHSC, WGHJC, WGHNC; L-shaped: the same with WGL; height adjusting WGDLJ, WGDLN, WGDLNE; pedestal WGDB, WGDM, WGDHB, WGDHM, WGDS, WGDJ, WGDN, WGDNE | pp.1724, 1725 |
| A | the listed lengths: 17 to 60 by T (straight, L-shaped); 15, 20, 30, 40, 50 (height adjusting); 20, 30, 40, 50, 60 (pedestal) | size tables |
| H | whole mm in the printed range: compact 6 to 10; standard 10 or 15 to 30; height adjusting 3 to 5 ... 42 by A; pedestal 3 to 12, 5 to 20 or 10 to 25 by A | size tables |
| T | compact 10, 12; standard 12, 15, 20, 25, 30; height adjusting whole mm, 2 to 5, 3 to 10 or 3 to 15 by A; pedestal whole mm, 2 to 15 | size tables |

Refused: any size the page does not offer for the type (the refusal names the printed list or range, and the compact or standard type that has the
size), WGLMC-15-8-10 (the page's example, but no table row lists A 15), and the angle type WGN (the thickness of its upright is not printed). A
missing hyphen is answered with the code.

## misumi.mssr.slide-screw

`MSSRA{D}{lead}-{L}-S{S}-Q{Q}`, `MSSRW{D}{lead}-{L}-F{F}-V{V}-S{S}-Q{Q}`, `MSSR{D}{lead}-{L}`, `MSSRN{D}{lead}` and `MSSRH{No}`, for
example `MSSRA812-300-S10-Q5`, `MSSRW1202-250-F20-V6-S8-Q6`, `MSSR812-300`, `MSSRN812` and `MSSRH8`. Source: MISUMI FA catalog 2019 US,
pp.850 and 851.

| Field | Allowed values | Source |
| --- | --- | --- |
| D and lead | 401, 402, 601, 602, 609, 618, 801, 802, 812, 824, 1002, 1015, 1030, 1202, 1218, 1236 | tables, pp.850 and 851 |
| L | whole mm in the range of the size, from 30, 40 or 50 to 150 ... 550 mm | tables, pp.850 and 851 |
| V, Q | the printed journal diameters of the size, 2.5 to 9 | p.850 table |
| F, S | whole mm, 2 to 3, 4 or 5 times V or Q as printed for the size; with leads 12 and 24 and V or Q 4, at most 11 | p.850 table and footnote |
| No. | bracket 6, 8, 10, 12 | p.851 bracket table |

Refused: anything the page does not print (the refusal names the printed list or range), steps that leave less thread than the nut
length A, and the alterations of p.850 (AC, AQ, SC, SQ, SW, SY, MC, MQ, BV, BC, ZC, ZQ, KV, KC and their extra letters), not modeled.

## misumi.sbrk.sensor-bracket

`{type}{size}`, for example `SBRK4-8`, `DSB12`, `DGSF10-150`, `DGMS16-300-100` or `DMS40-12`. Source: MISUMI FA catalog 2019 US, pp.2166 and 2167.

| Type | Size | Source |
| --- | --- | --- |
| SBRK | 4-8, 4-12 | p.2166 |
| DSB | 10, 12, 16 | p.2166 |
| DGSF, KDGSF | `{M}-{L}`: M 10, 12 with L 50 to 500, M 16 with L 50 to 600, 5 mm steps | p.2166 |
| DGM, KDGM | `{M}-{L}`: M 10, 12, 16; L 50 to 400, 5 mm steps | p.2166 |
| DGMS, KDGMS | `{M}-{L}-{S}`: as DGM; S 0 to L - 10, 1 mm steps | p.2166 |
| DSS, DMG, DMGFS | `{D}-{d or M}` as listed in the tables | p.2167 |
| DSG, DMS, DMSL | `{D}-{d or M}` with D 40 and 50 (DMSL 50) | p.2167 |

Refused as not modeled: DSG30-10 and DMS30-10, whose clamp screw counterbore is neither printed nor scalable.

## misumi.sfa.stepped-shaft

`{type}{D}-{L}-F{F}-P{P}[-M{M}][-T{T}][-N{N}][-LKC]` for a stepped shaft, for example `SFAH20-400-F25-P16-M10-T20`, and `{type}{D}-{L}[-NWC]` for a
shaft with retaining ring grooves, for example `SFAR20-300`. Source: MISUMI FA catalog 2019 US, pp.246 (one end stepped), 250 (both ends
stepped), 254 (one end stepped, the plain end tapped) and 272 (ring grooves). The type decides which letters follow; none is optional.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | the 77 types in the generator's README | pp.246, 250, 254, 272 |
| D | stepped 8, 10, 12, 13, 15, 16, 18, 20, 25, 30, 35, 40, 50 (black chrome up to 30); grooves 3, 4, 5, 6, 8, 10, 12, 13, 15, 16, 18, 20, 25, 30 (f8 types from 6) | ordering tables |
| L | whole mm in the range of D; 0.1 mm steps with LKC; black chrome up to 500. Stepped: shoulder to shoulder or end. Grooves: between the inner groove walls | ordering tables, pp.247, 251, 255 |
| F, T | whole mm, 2 to P x 5 (g6, D up to 30) or P x 4; F + L + T at most the printed Y | pp.246, 250, 254 |
| P | whole mm in the range of D and tolerance class; M + 3 at most P | pp.246, 250, 254 |
| M, N | the coarse threads printed for D; N3 at D12, D13 and D15 for g6 types only; N x 3 at most L when only the plain end is tapped | pp.246, 250, 254 |
| LKC | stepped shafts with D - P above 2 | pp.247, 251, 255 |
| NWC | no groove at the right end | p.272 |

Refused as not modeled: the precision types (`V` prefix), every other alteration, and threads whose bores would meet or run into the step.

## misumi.shsc.shaft-support

`{type}{D}-{H}` or `{type}{D}-HC{height}`, for example `SHBM16-25` or `SHSBS20-HC41.5`. Source: MISUMI FA catalog 2019 US, pp.318 and 319.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | set screw: SHSC, SHBM, SHSB, SHSA, wide SHSCN, SHBMN; slit: SHSBB, SHSBM, SHSBS, SHSBA, SHSBK, wide SHSBBN, SHSBMN, SHSBSN | pp.318, 319 type tables |
| D | 8 to 40 as printed; wide 10, 12, 16, 20, 25, 30, 35, 40 | pp.318, 319 size tables |
| H | the listed values of the D | pp.318, 319 size tables |
| HC | standard types: 0.1 mm steps, H min < HC < H max | pp.318, 319 alterations |

Refused: any D or H the page does not print (the refusal names the list, and the HC code when the height lies inside the range), HC with a wide
type, H and HC together, and wide types the page does not print (SHSBN, SHSAN, SHSBAN, SHSBKN).

## misumi.rgea.rack-gear

`{type}{module}-{nominal}-{holes}[-{alteration}]` (p.1504), `{type}{module}{holes}-{L}[-A{a}[-B{b}[-C{c}]]][-{alteration}]` (RGEAL types,
p.1506) or `{type}{module}{holes}-{L}[-K{k}-B{b}][-{alteration}]` (LRGEA types, p.1506), for example `RGEA1.0-500-A`,
`RGEAL2.0Z-300-A50-B100-C100-MC4` or `LRGEA2.0ST-900-K5-B200`. Source: MISUMI FA catalog 2019 US, pp.1504 and 1506.

| Field | Values | Page |
| --- | --- | --- |
| type | RGEA, RGEAR (economy), RGEAS, RGEAB, RGEAM, RGEAMR (economy); RGEAL, RGEABL, RGEASL, RGEAML; LRGEA, LRGEAS | tables |
| module | 0.5, 0.8, 1.0, 1.5, 2.0, 2.5, 3.0, as each type offers | tables |
| nominal | 100, 300, 500 or 1000, as printed per type and module | p.1504 |
| holes | N, A, ST, Z (p.1504); N, HT, ST, Z (p.1506) | Available Types and tables |
| L, A, B, C, K | whole mm; L 20 to 480 (280 for module 0.5 and 0.8 without holes) or 500 to 980; A, B, C 5 to 475; K 2 to 6 or 12; B 50 to 500 | p.1506 |
| alteration | MC or WMC with M 3, 4 (module 1.0) or 4, 5, 6 (1.5 to 3.0) | alterations |

## misumi.sgdt.steel-chain-guide

`SGDT{No.}{hole machining}-{L}`, for example `SGDT50ST-500`. Source: MISUMI FA catalog 2019 US, p.1534.

| Field | Allowed values | Source |
| --- | --- | --- |
| No. | chain number 40, 50, 60 | p.1534 table |
| hole machining | N (none), ST (side tapped), HT (back tapped), Z (side counterbored) | p.1534 table |
| L | 300, 500, 1000; sets the number of holes and their places | p.1534 table and Mounting Holes |

Refused: any other value (the refusal names the printed list) and a code without the hole machining. `SGDT50ST500` is answered with `SGDT50ST-500`.

## misumi.rng.return-guide

`RNG{No.}`, for example `RNG3`. Source: MISUMI FA catalog 2019 US, p.1522.

| Field | Allowed values | Source |
| --- | --- | --- |
| No. | 3, 4, 5 | p.1522, Return Guides table |

Refused: any other number (the refusal names the printed list) and `-SET`, the bracket set, which is not modeled.

## misumi.bgr.bearing-housing

`{type}{bearing}{seal}[-NA]`, for example `BGRR6000ZZ` or `BGCR6903DD-NA`. Source: MISUMI FA catalog 2019 US, pp.966-967 (standard with
pilot, retained).

| Field | Allowed values | Source |
| --- | --- | --- |
| type | BGRR, BGSR, BGCR, each with B or nothing; BARR, BASR, BACR, each also with a leading S; SBGRR, SBGSR, SBGCR | p.966 type table |
| bearing | 623 to 6210, the printed list (square: not 6010 and 6210; BA types: up to 6204; S types: 606 to 6204) | pp.966-967 tables |
| seal | ZZ, VV or DD; VV not for 623, 624, 605, 606; ZZ only for 6010 and 6210 | pp.966-967 |
| alteration | none or NA (bearing and retaining ring not assembled) | p.967 Alterations |

Refused: any other bearing (the refusal names the printed list), a type with a dash in the Available Types table (with the types that
are offered), a code without its seal, VV or DD where not offered, and any other alteration.

## misumi.fxca.cantilever-shaft

`<type><No.>-<Y>-F<F>-G<G>[-N<N>][-YKC][-WSC]`, for example `FXCA12-12-F15-G6` or `LXNCA20-25-F30-G10-N40`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | standard FXCA, PFXCA, SFXCA, HFXCA (D from 6), FXNCA, PFXNCA, SFXNCA; stepped FXDA, PFXDA, SFXDA; hex LXCA, PLXCA, SLXCA, LXNCA, PLXNCA (No. 3 to 15), SLXNCA | pp.920-921 |
| No. | 3 to 30; `A` sizes of the printed list (hex only 20A to 30A) | tables |
| Y, F, G | whole mm in the range of the No. and collar | tables |
| N | whole mm; required by the thread length configurable types and refused by the others | tables |
| YKC | Y tolerance only, same shape | p.921 |
| WSC | four wrench flats, standard and stepped | p.921 |

Refused: SET (the ring has no printed dimensions), every other alteration, SLXNC and HFXNCA.

## MISUMI toothed idlers (`misumi.agtf.toothed-idler`)

`{type}{teeth}{belt}` with a center bearing and `{type}{teeth}-{belt}-{d}` with a bearing on both sides, for example `AGTF40GT2060` and
`AGTFW30-GT2060-5`. Source: MISUMI FA catalog 2019 US, p.1425.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | AGTF, BGTF (center bearing), AGTFW, BGTFW (both sides) | p.1424 |
| teeth, belt | the printed pairs of each type; GT2, GT3 and GT5 belts (the generator's README) | p.1425 |
| d | both sides only: the one shaft diameter printed for the size | p.1425 |

Refused as not modeled: the alterations FC, NFC, LFC and RFC, and the 8YU belts of the same tables.

## misumi.se.cable-carrier

`<type>-<No.>-<bending radius>-<links>`, for example `SE14F-3-048-20`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SE (slit on the outer circumference) or SZ (inner) with 045F, 08F, 14F or 16F | p.740 |
| No. | 045F: 16; 08F: 16, 20, 30, 40, 50; 14F: 2, 3, 4; 16F: 2, 3, 4 | p.741 |
| bending radius | three digits, the list of the series; it does not change the straight solid | p.741 |
| links | 1 to the printed number for the series and radius, no leading zero | p.741 |

Refused: SE200F, SZ200F, SE300F and SZ300F (two bracket holes have no printed places), and SE14F-1 and SZ14F-1 (no F is printed).

## misumi.bsq.support-unit

`<type><No.>` for a square support unit, fixed side, for example `BSQM8`, `BSV10S` or `BSWD1022`. Source: MISUMI FA catalog 2019 US, pp.796-797.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | `BSQ`, `BSQM`, `BSV`, `BSVM`, `BSA`, `BSAM`, `BSWG`, `BSWGN`, `BSWD` | type tables |
| No. | the numbers each type's size table lists (see the generator's README); no other size and no option | pp.796-797 size tables |

Refused: an unlisted No. (with the near listed one where there is one, such as `BSV8` for `BSV8S`) and any suffix.

## misumi.fxhc.cantilever-shaft

`<type><No.>-<Y>-F<F>-MA<size>[-YKC][-WSC][-APC]`, `MSC<size>` in place of `MA<size>` for fine thread, for example `FXHC15-20-F22-MSC15-APC`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | FXHC, PFXHC, SFXHC (standard), FXJC, PFXJC, SFXJC (stepped), LXHC, PLXHC, SLXHC (hex) | pp.930-931 |
| No. | the rows of the type's table; a dash in a type's column is refused | pp.930-931 |
| Y, F | 1 mm steps within the range of the row, and Y + F at least the Table 1 value of the tapped hole | pp.930-931 |
| size | the sizes of the row; 15 and 25 are fine thread only (MSC); no fine thread 16 or 24 | pp.930-931 |
| options | YKC, WSC (not hex), APC, each once | p.931 |

## misumi.ws.idler-shaft

`WS{No.}`, for example `WS222S`. Source: MISUMI FA catalog 2019 US, p.1429.

| Field | Allowed values | Source |
| --- | --- | --- |
| No. | 010S, 112S, 116S, 122S, 216S, 222S | p.1429, Idler Shafts table |

Refused: any other number; the refusal names the printed list.

## misumi.mtwz.support-unit

`MTWZ[-{plate}]{Q}[-SET]` or `MTUZ{Q}`, for example `MTWZ15`, `MTWZ-CP15-SET` or `MTUZ10`. Source: MISUMI FA catalog 2019 US, pp.822
and 823.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | MTWZ (fixed side unit with collar and bearing nut), MTUZ (support side unit) | pp.822, 823 |
| plate | none, S (stop plate), CP (with a compact indicator mount), LP (with a large indicator mount, Q 12 and 15) | pp.822, 823 |
| Q | 8, 10, 12, 15 | size tables |
| SET | on MTWZ: with the support side unit | p.823 |

Refused: other Q values, `MTWZ-LP8` and `MTWZ-LP10` (the printed large plate does not fit them), `-SET` on MTUZ (the set is ordered from
the fixed side), and a code with a missing or extra hyphen (the refusal names the right code).

## misumi.msv.dowel-pin

`{type}{D}-{L}`, for example `MSV2-6` or `MSTM8-30`. Source: MISUMI FA catalog 2019 US, pp.2450 and 2451.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | MSV, MSVC (solid); MSTP, MSTPC, MSTPCS (tapped, rounded end); MST, MSTM, MSTMS (tapped, chamfered); THS, THSS (hollow); MTT (taper) | drawings and type tables |
| D | the sizes printed for the type, from 1 to 20 | size tables |
| L | a length printed in the row of the type and D, from 5 to 80 | size tables |

Refused: any D or L the page does not print (the refusal names the printed list), and MSTPCS6-10, whose thread depth the page leaves unclear.

## misumi.idp.idler-pin

`{type}{bearing No.}{S or W}-{A}-{B}`, for example `IDP6000S-16-35`. Source: MISUMI FA catalog 2019 US, p.1526.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | IDP (carbon steel), IDPS (stainless steel, only with S) | p.1526, Available Types |
| bearing No. | 6000, 6001, 6201, 6202, 6203, 6204 | p.1526 table |
| S or W | S (one bearing), W (two bearings) | p.1526 table |
| A | the five or six values printed for the pin, from 12 to 30 | p.1526, A Selection |
| B | screw length: the range printed for A, 10 mm wide, in 5 mm steps | p.1526, B Selection |

Refused: any other value (the refusal names the printed list or range), a code without S or W, and IDPS with W. `IDP6000S16-35` is answered with
`IDP6000S-16-35`.

## misumi.scsbr.bearing-fixing-collar

`{type}{D}-{Ds}`, with `-YC` for thread locking set screws, for example `SCSBS12-18` or `SCSBS20-23-YC`. Source: MISUMI FA catalog 2019 US,
p.344.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SCSBR, PSCSBR, SSCSBR, SCSRAW (short shoulder); SCSBS, PSCSBS, SSCSBS, SCSSAW (long) | type table |
| D, Ds | a pair with a dot in the type's column, D 3 to 40 | size table |
| YC | optional; not for SCSRAW or SCSSAW | alterations |

Refused: any other D or Ds, a dash in the size table (short types at D 17, 35 and 40; aluminum types at a Ds marked `*`; a few others),
and `-YC` on an aluminum type, each with the codes offered instead. A code without Ds or without a hyphen is answered with the real code.

## misumi.sdsj.d-cut-collar

`{type}{D}-{B}`, for example `SDSJ16-8` or `SSCDNJ30-12`. Source: MISUMI FA catalog 2019 US, p.360.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SDSJ, PSDSJ, SSCDSJ (slit); SDNJ, PSDNJ, SSCDNJ (split) | type tables |
| D | 10, 12, 15, 16, 20, 25, 30 | size table |
| B | 8 (D 10 to 20), 10 (D 25), 12 (D 30) | size table |

Refused: any other D or B. A code without B or without a hyphen is answered with the real code.

## misumi.cpj.jaw-coupling

`<type><D>-<spacer>-<d1>-<d2>` for a jaw coupling with set screws, for example `CPJ30-WH-8-10` or `CPJ14-BL-LDC3.175-RDC5`. Source: MISUMI FA
catalog 2019 US, pp.1116 and 1117.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | `CPJ` (round bores), `CPJK` (keyed bores) | p.1116 |
| D | 14, 20, 30, 40 (`CPJ`); 30, 40 (`CPJK`) | p.1116 size tables |
| spacer | `BL`, `WH`, `RD` | p.1116 |
| d1, d2 | a bore the size table lists for D, written as printed; `CPJ` also `LDC<size>` / `RDC<size>`: 1 mm steps and 3.175, 4.5, 9, 12.7, 15.875 inside the printed range; d1 ≤ d2 | pp.1116, 1117 |

Refused: D 55, 65, 80 and 104 as not modeled (no view shows their screws), an unlisted D or bore (naming the printed list and, where it
can be ordered, the `LDC` or `RDC` spelling), `GR` below D 55, d1 larger than d2 (with the swapped code), `LDC` or `RDC` on `CPJK` or in the
wrong place, and `LDC3.5` / `RDC5.5`, which the page's example writes but its text does not offer.

## misumi.cpdw.disc-coupling

`<type><D>-<d1>-<d2>` for a clamping disc coupling, for example `CPDW40-12-14` or `CPDD40-LDC8.5-14`. Source: MISUMI FA catalog 2019 US, p.1096.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | `CPDW`, `CPDT` (hubs of one diameter), `CPDD`, `CPDS` (flanged hubs) | p.1096 |
| D | 19, 25, 32, 40, 50 (`CPDW`, `CPDT`); 32, 40, 50, 63 (`CPDD`, `CPDS`) | p.1096 size tables |
| d1, d2 | a bore the size table lists for D, written as printed, or `LDC<size>` / `RDC<size>` in 0.1 mm steps inside the printed range; d1 ≤ d2 | p.1096 |

Refused: an unlisted D or bore (naming the printed list and, inside the range, the `LDC` or `RDC` spelling), d1 larger than d2 (with the
swapped code), `LDC` in the second place or `RDC` in the first, and the keyways `LK` and `RK` as not modeled.

## misumi.nhxc.countersunk-magnet

`<type><A>-<T>`, for example `NHXCC8-3`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | NHXCC, NHXCCH (round; H heat-resistant), NHXCS, NHXCSH (square) | p.2477 |
| A-T | 8-2, 8-3, 10-3, 10-4, 12-3, 12-4.5, 15-3, 15-5, 20-4, 20-5.5, 25-4, 25-6 | p.2477 |

A missing hyphen or a padded number (`8.0`) is refused with the code it stands for.

## misumi.neth.circular-post

`{type}{D}-{L}-F{F}[-G{G}][-SC{SC}]-M{M}-N{N}`, for example `ETKH15-210.5-F40-M6-N8` or `NETPS12-300-F40-G20-SC150-M8-N8`. Source: MISUMI FA
catalog 2019 US, pp.2220 (one end threaded and one tapped, both ends threaded) and 2221 (both thread lengths configurable). L is the body
only; SC runs from the body face at the M end.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | `NETH`, `ETKH`, `PETH`, `SETH`, `NETL`, `ETKL`, `PETL`, `SETL`, `PETP`, `SETP`, each with `S` for wrench flats, and `NETPS`, `ETKPS` | pp.2220, 2221 |
| D | 5, 6, 8, 10, 12, 15, 20, 25, 30, 35, 40, 50; 35 and up only for types starting with N, E or P | pp.2220, 2221 |
| L | the range of D; 0.1 mm steps, 0.5 mm for D 5, 35, 40, 50; on the pp.2220 types at least N x 3 + 2 | pp.2220, 2221 |
| F, G | the range of D in 0.5 mm steps; G only on the pp.2221 types | pp.2220, 2221 |
| SC | wrench flat types only, 0.5 mm steps, up to the printed maximum and L - l1; on the pp.2220 types W - N at least 2 when L - SC is N x 3 or less | pp.2220, 2221 |
| M, N | the threads listed for D | pp.2220, 2221 |

Refused as not modeled: the alterations FC, HL, LKC, ND and MD.

## misumi.hfc.end-cap

`{type}-{color}`, for example `HFC5-4040-B` or `HFC30A5-S`. Source: MISUMI FA catalog 2019 US, p.2721.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HFC5-2020, -2040, -2060, -4040, -4060, -404020, -2525, -2550; HFC30A5, HFC45A5, HFC60A5; HFCR5-2020 | p.2721 part number table |
| color | B (black), S (light gray); required | p.2721 |

Refused: a code without a color, other colors, sizes that are not listed (for 2080 the page says to use two HFC5-2040). A missing hyphen is
answered with the code it stands for.

## misumi.tbn.timing-belt

`{TBN|TUN}{number}{type}-{width}`, for example `TBN210MXL-025` or `TUN210L-050`. Source: MISUMI FA catalog 2019 US, pp.1434 and 1435.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | `MXL`, `XL`, `L`, `H`; `H` as `TBN` only | pp.1434, 1435 |
| number | the belt numbers listed for the type | pp.1434, 1435 |
| width | a width code whose column has a dot for that belt | pp.1434, 1435 |

Refused: a cell with a dot and a dash (`TBN194XL` to `TBN200XL` in `050`), and XL in width `019`, which the XL table gives no width in
mm for. `487MXL` and `240H` are drawn teeth x pitch long (989.584 and 609.6 mm), not the printed 989.56 and 609.50.

## misumi.tbo.timing-belt

`{type}-{belt}{width}-{teeth}`, for example `TBO-H100-1100` or `LTBJ-AT5150-800`. Source: MISUMI FA catalog 2019 US, pp.1444 (long)
and 1445 (open end).

| Field | Allowed values | Source |
| --- | --- | --- |
| type | TBOG, TBO, HTBOG, HTBO, PTBOG, TTBO (open end); LTBJ, LTBN, LTBR (long) | pp.1444, 1445 |
| belt | the belt types of the type: XL, L, H; S3M, S5M, S8M; P5M, P8M; T5, T10, AT5, AT10 | pp.1444, 1445 |
| width | a listed width code; open end only where the material has a tension value | pp.1444, 1445 |
| teeth | the printed range of the belt type, open end or long | pp.1444, 1445 |

Refused: a belt type the type does not come in, an unlisted width, a dash in the tension column, teeth outside the range. A missing
hyphen is answered with the code.

## misumi.ul.round-wire-spring

`{type}{D}-{L}`, for example `UL16-80` or `UTT6-35`. Source: MISUMI FA catalog 2019 US, pp.2540 and 2541.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | UL, UTT | p.2540 |
| D | outside diameter: UL 2, 3, 4, 5, 6, 8, 10, 12, 13, 16, 20; UTT 3, 4, 5, 6, 8, 10, 13, 16, 20 | pp.2540 and 2541 |
| L | free length, as listed for the type and D (`data/sizes.csv`), 5 to 80 | pp.2540 and 2541 |

The alteration `-LKC` is printed and refused as not modeled.

## misumi.wfspring.round-wire-spring

`{type}{D}-{L}`, for example `WF13-60` or `WM3-25`. Source: MISUMI FA catalog 2019 US, pp.2530 to 2533.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | WF, WL, WT, WM | pp.2530 to 2533 |
| D | outside diameter: 3, 4, 5, 6, 8, 10, 12, 13, 14, 16, 18, 20, 22, 27; WL also 2; WT not 12, 14 and 20 | pp.2530 to 2533 |
| L | free length, as listed for the type and D (`data/sizes.csv`), 5 to 100 | pp.2530 to 2533 |

The asterisk and the parentheses printed at some lengths are not part of the code. No alteration is printed; a suffix is refused.

## misumi.mfj.oldham-coupling

`{type}{D}-{d1}-{d2}[-KLH{b}][-KRH{b}]`, for example `MFJ44-15-20`, `MFJ55-LDC19.5-RDC21` or `MFJWK55-22-26-KLH8`. Source: MISUMI FA
catalog 2019 US, pp.1110 and 1111.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | MFJ, MFJWK (set screw), MFJC (clamping), MFJGWK (high rigidity set screw) | pp.1110, 1111 |
| D | 44, 55, 70; MFJGWK 45, 55, 70 | the dimension tables |
| d1, d2 | a listed bore of D, or `LDC`/`RDC` and a size in the printed range, in 0.1 mm steps (MFJGWK 1 mm); d1 at most d2 | the dimension tables and Alterations |
| KLH, KRH | b 8 on a 22 mm bore, b 10 on a 30 mm bore; keyed types, not with LDC or RDC | Alterations |

Refused: any D or bore the page does not list (the refusal names the list), LK and RK, the types MFJCLK, MFJCRK, MFJCWK, MFJCGWK and
MFJS as not modeled. A missing hyphen is answered with the code.

## misumi.geahb.spur-gear

`{type}1.5-{teeth}-15-[{shape}-]{bore}`, for example `GEAB1.5-20-15-B-8` or `GEAKBG1.5-30-15-A-10N`. Source: MISUMI FA catalog 2019 US,
pp.1480 and 1481 (Spur Gears, Pressure Angle 20 degrees, Module 1.5).

| Field | Allowed values | Source |
| --- | --- | --- |
| type | GEAHB, GEAB, GEAKB with the endings B, BB, BG or S (GEAHB, GEAHBB, GEAHBG, GEAHS, GEAB ... GEAKS) | p.1480 |
| teeth | 12-30, 32, 34-36, 38, 40, 42, 44-46, 48, 50, 52, 54-56, 58, 60, 62, 64-66, 68, 70, 72, 75, 80, 84, 85, 90, 95, 100, 120 | p.1481 |
| shape | A, B or K as the number of teeth and the bore allow; without it K for 12 and 13, else B | p.1480 |
| bore | straight: whole mm in the printed range, and 6.35; keyway: N sizes in the printed range, 10K with a tapped hole | p.1480 |

Refused: tooth counts p.1481 does not list, stainless steel at 15, 32 and 80 teeth, keyway bores in shape K, bore 9N, any face width
but 15.

## misumi.hbkts.extruded-bracket

`{type}[-{alteration}]`, for example `HBKTS5` or `HBLTS5-4-SET`. Source: MISUMI FA catalog 2019 US, pp.2696 and 2697.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HBKTST5, HBKTS5, HBKTSB5, NBLTS5, HBLTS5, HBLTS5-4, HBLTSB5, CHBLTS5, HBLTV5, HBLTVB5, HBKUS5, HBKUSB5, HBLUS5, HBLTH5, HBLTHB5, HBLTSW5, HBLTVW5, HBLTF5 | pp.2696 and 2697 part tables |
| alteration | one of C, SET, SST, SEU, SSU, SEP, SSP, SEC as p.2697 lists them for the type; none on NBLTS5 | p.2697 alteration tables |

Refused: a type without the 5 or a code with a missing hyphen (the refusal gives the code meant), `-4` on any type but HBLTS5, and
an alteration that p.2697 does not list for the type.

## misumi.hptss.sheet-bracket

`{type}[-SET]`, for example `HPTSS5` or `SHPTBDW5-SET`. Source: MISUMI FA catalog 2019 US, pp.2706, 2707 and 2708.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | steel: HPTSS5, HPTSSL5, HPTLS5, HPTLD5, HPTCUL5, HPTTS5, HPTTD5, HPTBS5, HPTBD5, HPTBDW5, HPTGS5; stainless steel: SHPTSS5, SHPTSSL5, SHPTLS5, SHPTCUL5, SHPTTS5, SHPTBS5, SHPTBD5, SHPTBDW5 | part tables |
| SET | the screws and nuts for the bracket come with it; the shape is the same | pp.2707 and 2708 alteration tables |

Refused: HPTSD5, HPTLN5, HPTUL5 and HPTWUL5 with their stainless forms, because the page leaves out a size they need (the refusal names it);
SHPTLD5, SHPTTD5 and SHPTGS5, which the page does not list; any other alteration.

## misumi.hblss.bracket

`{type}[-{alteration}]` for a thin or block bracket, for example `HBLSS5` or `HBLST5-P`; `HFBL5-{No.}-{L}[-{set}]` for a reinforcement
strut, for example `HFBL5-2020-300-SET`; `HBLPL5-4040[-DC{diameter}]` for the plate bracket, for example `HBLPL5-4040-DC12`. Source: MISUMI
FA catalog 2019 US, pp.2700 and 2701.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HBLSS5, HBLSSB5, HBLSD5, HBLSDB5, HBLST5, HBLBL5 | pp.2700 and 2701 part tables |
| alteration | one of SET, SST, SEU, SSU, SEP, SSP (only SET, SEU, SEP on the black HBLSSB5 and HBLSDB5), or P on HBLST5 | p.2700 alteration tables |
| No. | 2020, 2040, 4020 | p.2701 part table |
| L | 100 to 500 mm in 1 mm steps, the outer leg | p.2701 part table |
| set | one of SET, SST, SEU, SSU, SEP, SSP | p.2701 alteration table |
| diameter | 10 to 20 mm in 1 mm steps | p.2701 Through Hole table |

Refused: HBLSP5 (only the depth of its slot tabs is printed), HBLSD5-P (the page gives P for HBLST5), C and SEC on the struts (named in the part
number key, defined nowhere on the page), two alterations in one code, an L or DC outside its range, and a code that lacks a hyphen, L or
`4040` (the refusal gives the code meant).

## misumi.hblfsn5.tabbed-bracket

`{type}[-{alteration}]`, for example `HBLFSN5`, `HBLFSN5-4-SET` or `HBLFSSW5-C`. Source: MISUMI FA catalog 2019 US, pp.2692 to 2695.

| Field | Values | Source |
| --- | --- | --- |
| type | HBLFSNF5, HBLFSN5, HBLFSN5-4, HBLFSNB5, HBLFSNM5, CHBLFSN5, HBLFSNK5, HBLFSNE5, HBLFSR5, HBLFSSW5, HBLFSSWB5, HBLFSD5, HBLFSDK5, HBLFSDW5 | pp.2692 to 2695 part tables |
| alteration | one of C, SET, SST, SEU, SSU, SEP, SSP; SEC on HBLFSNF5, HBLFSN5, HBLFSNM5, CHBLFSN5, HBLFSR5, HBLFSD5 and HBLFSDW5; HBLFSNB5 and HBLFSSWB5 take C, SET, SEU and SEP only; HBLFSDK5 takes none | pp.2693 and 2695 alteration tables |

Refused: a code with a missing hyphen or with the 4 of `HBLFSN5-4` in the wrong place (the refusal gives the code meant), any other
alteration, and HBLFSL5, HBLFSLB5, HBLFSLM5, HBLFSNT5, HBLFUD5 and HABL5, each with the reason.

## misumi.geab.spur-gear

`{type}0.8-{teeth}-{B}-[{shape}-]{bore}`, for example `GEAB0.8-25-5-B-6` or `GEABS0.8-15-7-K-5`. Source: MISUMI FA catalog 2019 US,
pp.1474 and 1475 (Spur Gears, Pressure Angle 20 degrees, Module 0.8).

| Field | Allowed values | Source |
| --- | --- | --- |
| type | GEAHB and GEAB (brass), and both with N, B, G or S | p.1474 |
| teeth | the counts of the tables, 12 to 120 (`data/sizes.csv`); GEAB... 12 to 50 | pp.1474, 1475 |
| B | 7 for 12 to 15 teeth, 5 or 7 for 16 to 32, 5 for 33 to 50, 7 from 51 | pp.1474, 1475 |
| shape | K for 12 to 15, A or B from 16, not A with a tapped hole; without it K for 12 to 15, B for 16 to 50 | pp.1474, 1475 |
| bore | whole mm in the printed range, and 6.35 for 13 to 50 teeth | pp.1474, 1475 |

Refused: the tapped types from 51 teeth on (l2 is not printed), brass where the page prints a dash for its strength, and every alteration.

## misumi.hblfsr6.tabbed-bracket

`HBLFSR6[-{alteration}]`, for example `HBLFSR6` or `HBLFSR6-C`. Source: MISUMI FA catalog 2019 US, pp.2736 and 2737.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HBLFSR6 | p.2736 part table |
| alteration | one of C, SET, SST, SEU, SSU, SEP, SSP, SEC | p.2736 alteration tables |

Refused: a missing hyphen (the refusal gives the code meant), any other alteration, and HBLFSNK6, HBLFSNE6, HBLFSH6 and HABL6, each with
the reason.

## misumi.hblts845.extruded-bracket

`{type}[-{alteration}]`, for example `HBLTSW8` or `HBLTD8-45-C`. Source: MISUMI FA catalog 2019 US, pp.2820 and 2821.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HBLTSW8, HBLDSWT8-45, HBLTS845-6L, HBLTS845-6R, NBLTD8-45, HBLTD8-45, HBLUD8-45 | pp.2820 and 2821 part tables |
| alteration | one of SET, SST, SEU, SSU, SEP, SSP, SEC on HBLDSWT8-45, NBLTD8-45, HBLTD8-45 and HBLUD8-45; C on HBLTD8-45 and HBLUD8-45 | pp.2820 and 2821 alteration tables |

Refused: a code without its hand or without `-45` (the refusal gives the code meant), HBLDSWT8-45-C, any other alteration, and
HBLTDW8-45 and HBLUDW8-45, which this generator does not make.

## misumi.hblss6.bracket

`{type}[-{alteration}]`, for example `HBLSS6`, `HBLSD6-P` or `HBLTT6-C`. Source: MISUMI FA catalog 2019 US, pp.2742, 2743, 2746 and 2747.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HBLSS6, HBLSSB6, HBLSD6, HBLSDB6, HBLSD6-50, HBLST6, HBLSP6 | p.2747 |
| type | HBLTH6, HBLTF6, HBLTSW6, HBLDSW6, HBLDSWT6 | pp.2742 and 2743 |
| type | NBLTT6, HBLTT6, HBLUT6, HBLUF6, HBLTTW6, HBLTFW6 | p.2746 |
| alteration | P (moved holes) on HBLSD6 only | p.2747 |
| alteration | C (M5 cover taps) on HBLTH6, HBLTF6, HBLTT6, HBLUF6, HBLTTW6 and HBLTFW6 | pp.2742 and 2746 |
| alteration | SET, SST, SEU, SSU, SEP, SSP on the thin brackets, SET, SEU, SEP on the black ones; those six and SEC on HBLTF6, HBLTT6, HBLUT6, HBLUF6, HBLTTW6 and HBLTFW6 | pp.2742, 2746 and 2747 |

One alteration per code. Refused: every other combination, HBLTH6 with a screw set (the page prints that row as HBLH6), HBLST6-P,
HBLSTB6, and a code without its hyphen (the refusal gives the code meant).

## misumi.hblcs.frame-bracket

`{type}[-{alteration}]`, for example `HBLBCA5` or `HBL45TS5-C`. Source: MISUMI FA catalog 2019 US, pp.2702, 2703 and 2750.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | corner blind brackets HBLBCA5, HBLBCB5, HBLBCA6, HBLBCB6, with S in front for stainless steel; angled brackets HBL45TS5, HBL45TD5, HBL135TS5, HBL135TD5 | pp.2702, 2703 and 2750 part tables |
| alteration | angled brackets only, one of SET, SST, SEU, SSU, SEP, SSP; C on HBL45TS5 and HBL135TS5 | p.2702 alteration table |

Refused: a code without its size or its hyphen (the refusal gives the code meant), Z5 (no counterbore size is printed), and the corner bracket
sets HBLCS5-B, HBLCS6-B, HBLCD5-S and HBLCD6-S (the inside of the casting is not printed). HBLCR5 belongs to `misumi.hblcr.corner-bracket`.

## misumi.bch.ball-roller

`{type}{No.}` for a ball roller, for example `BCHG24`, and `{type}{length}` for a ball roller unit, for example `BUHL400`. Source:
MISUMI FA catalog 2019 US, pp.1200 and 1201.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | BCHG, BCHO, BCHT, BCHW, BCHY, BCHC, BCHE, BCHH, BUHL, BUHA | pp.1200, 1201 |
| No. | BCHG 24; BCHO 32; BCHT 42; BCHW 20, 26; BCHY 69; BCHC 40; BCHE 55; BCHH 50 | p.1201 tables |
| length | 200, 400, 600 (BUHL and BUHA) | p.1200 table |

Refused: any No. or length the page does not print for that type; the refusal names the printed list. A leading zero is refused with
the code without it.

## misumi.jpqs.locating-pin

`<type><shape><D>-<P>` or `<type><shape><D>-P<P>-L<L>-B<B>`, for example `JPQSTA6-4.00` and `FPQSTA6-P4.00-L10-B5.5`, then `-RC` or
`-LAC`. Source: MISUMI FA catalog 2019 US, pp.1580 and 1581.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | JPQS, SJPQS (all forms); GJPQS, CJPQS (P configurable); FPQS, GFPQS, SFPQS, CFPQS (P, L, B configurable) | p.1580 material table |
| shape | TB round with P from the list (JPQS, SJPQS); TA round, TD diamond | pp.1580, 1581 |
| D | the table's rows; 6T, 8T, 10T, 12T, 13T, 16T, 20T carry the smaller thread | pp.1580, 1581 |
| P, L, B | the listed values or ranges of the D row; the diamond has a higher least L and, on some D, a lower most B | pp.1580, 1581 |
| alteration | RC with D-P 2 or more; LAC inside its table; not both; none on TB | p.1581 |

## misumi.jpn.locating-pin

`<type>BB<D>-<P>`, `<type><shape><D>-<P>`, `<type><shape><D>-P<P>-L<L>-B<B>` or `<type><shape><D>-P<P>-L<L>-B<B>-ML<ML>`, for example `JPNBB3-3.5`,
`JPNA3-5.20`, `FPNA5-P6.00-L5-B4.0` and `FPNLA8-P9.51-L8-B4.0-ML8`, then `-SC<width>`. Source: MISUMI FA catalog 2019 US, pp.1548 and 1549.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | JPN, GJPN, SJPN, HJPN, CJPN (P configurable); FPN, GFPN, BFPN, SFPN, HFPN, CFPN (P, L, B); FPNL, GFPNL, SFPNL, CFPNL (P, L, B, ML) | p.1548 material table |
| shape | BB round with P from the list (JPN, SJPN, CJPN); A round; D diamond (not for HJPN, CJPN, BFPN, CFPNL) | pp.1548, 1549 |
| D | 3, 4, 5, 6, 8, 10, 12, 16, 20; for BB up to 10 | pp.1548, 1549 |
| P, L, B, ML | the listed values or ranges of the D row, in steps of 0.01, 1, 0.1 and 1 mm; the FPN diamond has lower limits on some D | pp.1548, 1549 |
| SC | whole width from P-3 to P-1, at least D; round heads with B over 11 | p.1549 alteration table |

Refused: `-LAC` (the hole diameter is not printed), `-NNC` (the size of the relief is not printed) and `-SC` with B 11 or less (the page does not say how far the
flats run).

## misumi.jpflat.locating-pin

`<type><tolerance><D>-<P>` or `<type><tolerance><D>-P<P>-L<L>-B<B>`, for example `JPDA8-12`, `SJPDPC10-14.01` and `CFPDC12-P15.97-L12-B3.5`, then `-MH`,
`-RC` or `-CN`. Source: MISUMI FA catalog 2019 US, pp.1586 and 1587.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | JP, GJP, BJP, SJP, HJP, CJP (L and B fixed by D); FP, GFP, BFP, SFP, HFP, CFP (P, L, B configurable) | p.1586 material table |
| tolerance | DA (m6), DPA (p6): P from the list, JP types only; DC (m6), DPC (p6): P in 0.01 steps | p.1586 material table |
| D | 1, 2, 3, 4, 5, 6, 8, 10, 12, 13, 16, 20; not 13 and 20 of SJPDA and SJPDPA, not 20 of CJPDA and CJPDPA | pp.1586, 1587 |
| P, L, B | the listed values or ranges of the D row, in steps of 0.01, 1 and 0.1 mm | pp.1586, 1587 |
| alteration | MH with D 12 or more and B at least the thread depth plus 4; RC with P-D 2 or more; CN with D 3 or more; one at a time | p.1587 |

## misumi.tns.chain-tensioner

`{type}{D}-Y{Y}-F{F}-L{L}` for a link bar tensioner, for example `TNSRL15-Y12-F10-L50`, and `SDPT{D}` for a slide plate, for example
`SDPT8`. Source: MISUMI FA catalog 2019 US, p.1530.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | TNSRL (black oxide), TNSNL (electroless nickel plating), SDPT (slide plate) | p.1530 |
| D | link bar 6, 8, 10, 12, 15, 17, 20; slide plate 8, 10, 12 | p.1530 tables |
| Y | whole mm, 7 to 50 | p.1530 Part Number table |
| F | whole mm, 6 to 75 for D 6, 8 and 10; 10 to 75 for D 12, 15, 17 and 20 | p.1530 Part Number table |
| L | whole mm, 30 to 200 | p.1530 Part Number table |

Refused: any D, Y, F or L the page does not print (the refusal names the printed list or range), and the idler set THBS of p.1531 (not modeled).

## misumi.gdt.chain-rail

`{type}{No.}-{L}`, for example `GDT50-450`. Source: MISUMI FA catalog 2019 US, p.1533.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | GDT (raised track), GDC (channel) | p.1533 type table |
| No. | chain number 40, 50, 60 | p.1533 size table |
| L | 450, 950, 2000 | p.1533 size table |

Refused: any other number or length (the refusal names the printed list). `GDT50450` is answered with `GDT50-450`.

## misumi.ckz.caster

`{type}{D}-{wheel}`, for example `CKZJ65-P` or `CSTUN75B-R`. Source: MISUMI FA catalog 2019 US, pp.3140 and 3141.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | CKZJ (swivel), CKZK (fixed), CGZJ (low profile swivel), CSTUN (screw-in), CSTUNS (screw-in with brake) | pp.3140, 3141 |
| D | CKZJ: 50, 65, 75, 80, 100; CKZK and CGZJ: 50, 65, 75; screw-in types: 50A, 50B, 65A, 65B, 75A, 75B (A is M12, B is M16) | size tables |
| wheel | CKZJ and CKZK: H, P, N, D (CKZJ80 and CKZJ100: N only); CGZJ: P, N, D; screw-in types: R | size tables and the footnote on p.3140 |

Refused: any other D or wheel material (with the near code when there is one), and CLTUN and CLTUNS as not modeled (their table has
no b or t).

## misumi.hxf.magnet-with-holder

`<type><D>`, for example `HXUMN16` or `HXMN-S20`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HXF, HXU, HXUM, HXUS, HXUMN, HXUSN, HXUMNH, HX, HXM, HXMN, HXMN-S, HXSNS, HXMNH (p.2480); HXG, HXGS, HXD, HXK, HXE (p.2481) | type tables |
| D | per type: 4 to 25; the samarium-cobalt types (HXU, HXUM, HXUS, HX, HXM) start at 6 | size tables |

## misumi.dnr.din-rail

`{type}-{L}`, `{type}-{M}` or the type alone, for example `DNR274-1000`, `SERCC-200`, `EYST`, `ETB3-4`. Source: MISUMI FA catalog 2019 US, pp.2178 and 2179.

| Field | Allowed values | Source |
| --- | --- | --- |
| DIN rail | DNR274, DNR314, DNR315 with L 1000 | p.2178 tables |
| sensor rail | SERCC with L 200, 300, 500 | p.2179 table |
| strip bracket | EYST, EYSTE, without a size | p.2179 table |
| grounding block | ETB3, ETB6, ETB12 with M 4, 5, 6 | p.2179 table |

Refused: DIN rails with L 100, 150 and 200 as not modeled (the page says they are cut at random positions, so their slots have no defined place), and any
other L or M. A code without its hyphen is answered with the code it stands for: `ETB34` with `ETB3-4`.

## misumi.hok.knurled-knob

Handwheels: `{type}{D}[-{d}]`, `{type}{D}-HC{d}` or `{type}{D}-SC{n}`, for example `HOK50-10`, `HOKP63-12`, `HBK50-HC10`. Knobs with a stud:
`{type}{M}-{L}`, thick `{type}{M}-{L}-{A}`, for example `NOB3-10`, `NOBA4-6-7`. Tapped knobs: `{type}{M}`, thick `{type}{M}-{A}`, `NKMS{M}-MC`,
for example `NKMS6-MC`. Source: MISUMI FA catalog 2019 US, pp.3210 and 3211.

| Field | Allowed values | Source |
| --- | --- | --- |
| handwheel type | with set screw: HOK, HOKW, HOKS, HOKN, HOKNW, HOKNS; without: HBK, HBKW, HBKN, HBKNW, HBKNS; with slit: HOKP, HOKNP. N is without handle, W clear anodize, S stainless steel | p.3210 type table |
| D, d | 40-8, 50-10, 63-12, 80-16; also 40-6, 50-8, 63-10, 80-12 for HOK and HOKN; D 40, 50, 63 with slit. d left out is the first value | p.3210 size table |
| HC | bore in 1 mm steps: D 40: 8 to 12, 50: 10 to 15, 63: 12 to 20, 80: 16 to 24; not with slit | p.3210 Alterations |
| SC | square hole in 1 mm steps: D 40 and 50: 10 to 12, 63: 10 to 15, 80: 10 to 23; the types without set screw only | p.3210 Alterations |
| knob type, stud | NOB, NOOS, NOBB, NOOSF, stepped NKB, NKOS, NKBB, NKOSF; thick NOBA, NOOSA, NOBAB, NOOSAF, stepped NKBA, NKOSA, NKBAB, NKOSAF | p.3211 type tables |
| knob type, tapped | NOM, NOMS, NOMB, stepped NKM, NKMS, NKMB; thick NOMA, NOMSA, NOMAB, stepped NKMA, NKMSA, NKMAB | p.3211 type tables |
| M | 3, 4, 5, 6, 8, 10 | p.3211 |
| L | the stock lengths of the size; 1 mm steps between the shortest and the longest for the types ending in F | p.3211 |
| A | thick knobs only: the head thicknesses printed for the thread size | p.3211 |
| MC | NKMS6, NKMS8 and NKMS10 | p.3211 Alteration |

Refused: any other size (the refusal names the printed list or range), HBKS (printed as a dash), KC and, on the types with set screw, SC (not modeled:
the page does not fix the shape). A code that lacks one hyphen is answered with the codes it stands for: `HOK408` with `HOK40-8`.

## misumi.ajst.adjusting-bolt

`{type}{M}-{L}`, for example `AJST8-25`. Source: MISUMI FA catalog 2019 US, pp.1710 and 1711.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, hexagon head | coarse thread: AJST (black oxide), AJSTM (nickel plated), AJSTS (stainless steel); fine thread: AJSTF, AJSTMF, AJSTFS in the same order | p.1710 |
| type, hexagon head and short neck | AJSTC, AJSTCM, AJSTCS; fine thread: AJSTCF, AJSTCMF, AJSTCFS | p.1710 |
| type, hexagon head with hex socket | AJSTR, AJSTMR, AJSTSR, coarse thread only | p.1711 |
| type, knurled knob with hex socket | AJKTN, AJKTNM, AJKTNS; fine thread: AJKTNF, AJKTNMF | p.1711 |
| type, thin knurled knob | AJSTK, AJSTKM, AJSTKS, coarse thread only | p.1711 |
| M | the sizes with a dot for the type, out of 3, 4, 5, 6, 8, 10, 12 and 16; AJSTC and AJSTR types 4 to 8, AJSTK types 3 to 8 | p.1710, p.1711 size tables |
| L | 5 mm steps inside the range printed for the size, from 10 to 150 mm | p.1710, p.1711 size tables |

Refused: a size with a dash for the type (the refusal names the codes that are offered), any other M (with the printed list), an L outside the
range or between the steps. `AJST825` and `AJST-MF8-25` are answered with the code they stand for.

## misumi.sp25b.sprocket

`{type}{teeth}-{S or N}-{bore}`, for example `SP25B16-N-10` or `SSP35B17-S-11`. Source: MISUMI FA catalog 2019 US, pp.1512 and 1513.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SP25B, SP35B (carbon steel), BSP35B (black oxide), SSP25B, SSP35B (stainless steel) | type tables |
| teeth | SP25B: 16-26, 28, 30, 32, 34-36, 38, 40; SSP25B: 16-26, 28, 30, 32; BSP35B: 9-26, 28, 30, 32, 34-36, 38, 40; SP35B: the same from 10; SSP35B: 10-18, 20-24, 30, 32, 40 | size tables |
| S or N | S (plain pilot bore; not for BSP35B) or N (keyway and two tapped holes) | size tables |
| bore | S: the one pilot bore of the size, 8 to 12; N: the bores printed for the size, from 10 to 20 (25B) or 30 (35B); 10K is a 10 mm bore with a 4 mm keyway | size tables |

Refused: SP35B9 (the page prints Dp 27.5 for it and 27.85 for BSP35B9), any number of teeth or bore not printed for the type (the refusal
names the printed list), and the chains of the same pages, which are not modeled.

## misumi.strcb.stopper-bolt

`{type}{M}-{L}`, for example `STRB6-20`, `STSCC10-60`, `STCB6-20` or `STBA10-50`; `{type}{M}-LC{L}` for the 1 mm length alteration
of the stopper bolts (`STRB10-LC41`). Source: MISUMI FA catalog 2019 US, pp.1696 and 1697.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, stopper bolts | fine thread STRCB, STRCN, SSTRCB, hex socket STRCC, STRNCC, SSTRCC; coarse thread STRB, STRN, SSTRB, STRC, STRNC, SSTRC | p.1697 |
| type, stopper screws | STSCC, STSNCC, SSTSCC (fine thread) | p.1697 |
| type, round head locating bolts | fine STCB, STCBM, SSTCB, hex socket STCCM, SSTCC; coarse STBB, STBBM, STBBS, SSTBB, STBC, STBCM, SSTBC | p.1696 |
| type, round tip locating bolts | fine STCA, STCAM, SSTCA; coarse STBA, STBAM, STBAS, SSTBA | p.1696 |
| M | stopper bolts 4 to 12 (3 for STRB and STRN only), screws 4 to 12, locating bolts 4 to 12 (16 for STCB, STBB, STCA, STBA) | size tables |
| L | stopper bolts: 5 mm steps inside the printed range; all others: the printed list of the type and size | L tables |
| LC | stopper bolts only: whole mm, more than the shortest and less than the longest L | p.1697 |

Refused: any size or length the page does not print for the type (the refusal names the list and, where there is one, the near
code), and STCC, which the table marks with a dash.

## misumi.sfrhp.stepped-rotary-shaft

`{type}{D}-{L}-F{F}-P{P}[-{alteration}]`, for example `SFRHP25-200-F25-P15` or `SFRHP25-200-F25-P15-SC10`. Source: MISUMI FA catalog 2019 US,
pp.870 and 871.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SFRMHP (D h9, P h7), SFRMGP (h9, g6), SFRHP (h7, h7), SFRP (g6, g6), each also with N (no finish), P (nickel plated) or S (stainless steel) in front; HFRP (g6, g6, alloy steel) | p.870 |
| D | h9 types 6, 8, 10, 12, 15, 20, 25, 30, 35; h7 types also 17, 40, 50; g6 types also 13, 16, 18, 22; SSFRMHP and SSFRMGP not 6; SSFRP not 13, 16, 18, 22; HFRP 15, 20, 25, 30, 35, 40, 50 | p.870 ordering tables |
| L | the thick part alone, 0.1 mm steps in the range of D: from 15, 24 or 40 to 498, 798, 898 or 998 mm | p.870 ordering tables |
| F | length of the step, 0.1 mm steps, 2 mm to P x 5; L + F at most the printed Y | p.870 ordering tables |
| P | whole mm, from the smallest value of D to less than D | p.870 ordering tables |
| alteration | one of LKC (L less than 800), CKC (not h9; L up to 450 or 600), UC (whole mm from 1, D up to 12), SC (whole mm from 0); UC and SC count from the shoulder and their cut must end within L | p.871 |

Refused: any D, L, F or P the page does not print (the refusal names the range, and for a D the types that have it), the other printed
alterations as not modeled, and more than one alteration.

## misumi.pmxrb.indexing-plunger

`{type}{M}` for the lever, switch lever and push button types, for example `PMXRB10`; `{type}{M}-{B}` for the fine threaded lever types, for
example `PXVBK16-8`; `{type}{B}` for the plate mounted types, for example `PXSPL6`. Source: MISUMI FA catalog 2019 US, pp.1770 and 1771.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | PMXRB, PMXRM (lever); PXVB, PXVBK, SPXVB, SPXVBK (lever, fine thread; K with lock nut); PMXSR, PXSR (switch lever); PMXPB, PMXPM (push button); PXSP, PXSPL (plate mounted, plate on the right or left) | pp.1770, 1771 |
| M | PMXRB, PMXRM: 10, 12; PXVB types: 16, 20; PMXSR, PXSR: 12, 16, 20; PMXPB, PMXPM: 10, 12, 16 | size tables |
| B | PXVB types: 6, 8, 10 for M16 and 8, 10, 12 for M20; PXSP, PXSPL: 6 | size tables |

Refused: any size the page does not print, with the printed list. A PXVB code without B or without its hyphen, with B of the other M, or with M
and B swapped is answered with the codes it can stand for.

## misumi.pbt.pillow-block

`{type}{D}`, for example `PBR15`, `HBT15`, `PDR15` or `PDRCP12`. Source: MISUMI FA catalog 2019 US, pp.1050 and 1051.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | pillow blocks PBT, PBR, PBRS, PBRSX; diamond flanges HBT, HBR, HBRS, HBRSX; cast iron pillow blocks PDR, PDB, PDRCP | pp.1050, 1051 |
| D | PBT, PBR, PBRS, HBT and HBRS: 10, 12, 15, 17, 20, 25, 30; HBR: also 8; PBRSX and HBRSX: 10 to 25; PDRCP: 12 to 30; PDR and PDB: 12 to 50 | size tables |

Refused: any D the page does not print for the type (the refusal names the type that has it, or the printed list), and any suffix, because
no alteration is printed. The flanged and take-up units of pp.1052 and 1053 are `misumi.hdh.bearing-unit`.

## misumi.hnfjn.compact-mounts

`HNFJN{D}-{M}-{A}`, `HNFJR{D}-{M}-{A}`, `SQCM{No.}` and `HFDANK{No.}[-{alteration}]`, for example `HNFJN28-8-50`, `SQCM6` or `HFDANK8-SET`. Source:
MISUMI FA catalog 2019 US, pp.2930 and 2931.

| Field | Allowed values | Source |
| --- | --- | --- |
| D, M | 28-8, 38-12, 48-8, 48-12, 58-8, 58-12 | p.2930, Rotary Type table |
| A | 20, 50, 100 with M 8; 30, 80, 100 with M 12 | p.2930 |
| No. | SQCM and HFDANK: 6, 8 | pp.2930 and 2931 |
| alteration | HFDANK only: SET or SST (screw and nut set; the anchor is the same) | p.2931, Part Number Alterations |

Refused: any D, M, A or No. the page does not print (with the near code where there is one), an alteration on SQCM, and HFSANK and HFSANKW,
which the page draws only as isometric sketches.

## misumi.smkb.spacer-washer

Spacers, collars and washers. Source: MISUMI FA catalog 2019 US, pp.2320 and 2321.

| Code | Fields | Source |
| --- | --- | --- |
| `SMKB{No}-{L}` | No 2, 2.6, 3, 4, 5, 6, 8, 10; L from the lengths printed for the No | p.2321 |
| `TASC{V}-{t}-{L}` | V 1, 1.5, 2, 2.5, 3, 3.5, 4, 5; t 0.5 or 1; L 3.0 to 20.0 in 0.5 steps | p.2321 |
| `{type}{No}-{L}[-LKC]` | SGP, SGPBB, STPG, STPGB, STPGH, STPGHB; No 6A to 40A; L in 0.5 steps in the range printed for the No | p.2321 |
| `WLM{No}`, `WLS{No}` | 3, 4, 5, 6, 8, 10, 12 | p.2320 |
| `WLHM{No}`, `WLHS{No}` (with pilot) | 4, 5, 6, 8, 10, 12 | p.2320 |
| `{type}-{shape}-D{D}-V{V}[-X{X}]-T{T}[-HH]` | KWSC, KWSB, KWSM, KWSS; shape A to E (A has no X); D 10.0 to 20.5 in 0.5 steps or 21 to 50; V 3 to 30; X 4.0 to 48.0; T 3.0 to 10.0; HH for KWSB and KWSC in shape A | p.2320 |

Shape limits (p.2320): A (D-V)/2 at least 3. B V/2+2 to D/2-1 for X. C V+4 to D-2. D X at least V+2 and at most D-V-3, V at most D/2-4. E V at most D/2-4,
X at most (D-V)/2-1.5.

Refused: every value the pages do not print (the refusal names the printed list or range, and the near code where there is one). A missing
hyphen is answered with the code.

## misumi.mpra.pillow-block

`{type}{size}`, for example `MPRA10`, `MPBA16`, `MHCTS16` or `MHCTW-S30`. Source: MISUMI FA catalog 2019 US, pp.456-457.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | MPRA, MPSA, MPCA (round, square, compact flange), MPBA (tall block); MHCTS, MHCTW (tall block compact, single and double), MHCAS, MHCAW (wide block compact, single and double), each of these four also with seals as -S | type tables of pp.456, 457 |
| size | the shaft diameter in mm: MPRA, MPSA, MPCA and MPBA 6, 8, 10, 12, 13, 16, 20, 25, 30; the MHC types 10, 12, 16, 20, 25, 30 | size tables of pp.456, 457 |

Refused: any other size (the refusal names the printed list), a sealed form of MPRA, MPSA, MPCA or MPBA (none is printed), and an `S` after the
size, an `S` without its dash or a leading zero (the refusal names the right code).

## misumi.klka.bar-clamp

`{type}{D}-{P}` for an arm type, for example `MKA10-30`, and `{type}{D}-{L}` for a bar type, for example `BCLB16-70`. Source: MISUMI FA catalog
2019 US, p.2274.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | arm: KLKA (black oxide), MKA (electroless nickel plating), ALKA (aluminum alloy), SLKA (stainless steel); bar: BCLB, BCLM, BCLA, BCLS in the same order | p.2274 type tables |
| D | arm: 8, 10, 12, 15, 20, 25, 30, 35 (SLKA up to 30); bar: 6, 8, 10, 12, 13, 15, 16, 20 (BCLA: 8, 10, 12, 13, 20) | p.2274 size tables |
| P | the three lengths listed for D, 12 to 90 mm, from the shoulder to the end of the arm | p.2274 upper table |
| L | the two lengths listed for D, 25 to 70 mm, from the head to the end of the bar | p.2274 lower table |

Refused: any D, P or L the page does not print (the refusal names the printed list), and a D that is not offered in the type (the refusal names the
types that have it).

## misumi.slan.shouldered-pin

`{type}{shape}{tip}{D}-P{P}-B{B}-L{L}-A{A}-E{E}` for a threaded pin, for example `SLANAA6-P6.8-B14-L8-A30-E2`; without L for a set screw
pin, and without E for tip B, for example `SLATAB8-P7.5-B15-A60`. One alteration may follow. Source: MISUMI FA catalog 2019 US, pp.1650 and 1651.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SLAN, TSLAN, R-SAN, D-SAN (threaded); SLAT, TSLAT, R-SAT, D-SAT (set screw flat) | material tables |
| shape, tip | A round, D diamond; then A tapered, B tapered and rounded | pp.1650, 1651 |
| D | 6, 8, 10, 10T, 12, 16 | pp.1650, 1651 |
| P | 0.1 steps in the range of the D row; also written `P7` or `P7.50` | pp.1650, 1651 |
| B | whole mm, 2 to 30, at most 4 x P; from 5 on D-SAT | pp.1650, 1651 |
| L | threaded only: the list of the D row; the values in parentheses for round pins without Dicoat only | p.1650 |
| A | 30, 60, 90, 120; not 30 with tip B | pp.1650, 1651 |
| E | tip A only: whole mm, 1 to 10, leaving a flat end of 0.73 or more (Dicoat 2 or more) | pp.1650, 1651 |
| alteration | KC (diamond), KD (round, P at least 2 under H), SC; MC and FC (threaded; FC not Dicoat) | Alterations table |

Refused: MK and RTC (no position printed), two alterations together, MC sizes other than M3, M4, M5, M6, M8, M10 and M12.

## misumi.kbyk.post-clamp

`{type}{D}` for a clamp, for example `KBYK20` or `ALQD20`, and `{type}{D}-{L}` for an anti-rotation clamp with its post, for example
`KBYMS15-250`. Source: MISUMI FA catalog 2019 US, pp.2270 and 2271.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, clamp alone | KBYK (black oxide), KBYM (nickel plated), KBYS (stainless steel) | p.2270 |
| type, clamp with post | KBYKS, KBYMS, KBYSS | p.2270 |
| type, square and round bore | BLQD, NLQD, ALQD, HLQD, SLQD | p.2271 |
| type, two square bores | BLQQD, NLQQD, ALQQD, HLQQD, SLQQD | p.2271 |
| D | 10, 12, 15, 20, 25 | size tables |
| L | only with a post: D 10: 100, 150, 200; D 12, 15, 20: 100, 150, 200, 250, 300; D 25: 200, 250, 300 | p.2270 Available Types |

Refused: any other D or L (the refusal names the printed list), a set without its length, and a clamp alone with a length (the refusal names the set).

## misumi.pcwn.clamp-plate

`{type}{A}-{T}-{L}` for a clamp plate or a shim, for example `PCWN50-20-100` or `CPWC50-2-75`, and `{type}{M}-{L}` for a grub screw set
with a swivel pad, for example `SGBS10-50`. Source: MISUMI FA catalog 2019 US, pp.1720 and 1721.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | plates PCWN, PCW, PCWJ; shim CPWC; ball point SGBS, SGBSN; thrust point SGTS, SGTP, SGTPP; stainless SGKS; rubber pad SGKG; flanged pad SGKA | pp.1720 and 1721 |
| A | 12, 15, 16, 19, 25, 30, 40, 50 | p.1721 tables |
| T | plates 12, 15, 20; shims 0.1, 0.2, 0.5, 1, 2, 4 | p.1721 tables |
| M | SGBS and SGBSN 8, 10, 12; SGTS 6 to 20; SGTP and SGTPP 8 to 16; SGKS 4 to 10; SGKG and SGKA 4 to 16 | tables |
| L | plates and shims 50, 75, 100, and 30 up to A 16; sets the listed lengths of the size | tables |

Refused: any A, T, M or L the page does not list for the type (the refusal names the printed list, and the SGTS code for an SGTP or SGTPP
size that exists only there). A missing hyphen is answered with the code.

## misumi.slcb.hex-post

`{type}{B}-{L}`, with `-M{M}-N{N}` on the types with configurable threads and `-LKC` or `-LVC` on the types with configurable L, for example
`BSLCB5.5-12`, `SLCG5-20`, `LSBRK13-100`, `LSFB6-42-LKC` or `LSBF10-200-M4-N6`. Source: MISUMI FA catalog 2019 US, pp.2208 and 2209. L is the
hexagon only; M is the left end of the side view, N the right.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | small: SLCB, BSLCB, PSLCB (both ends tapped), SLCG, BSLCG, PSLCG (stud and tapped end); L selectable: LSBRK, PLSBRK, SLSBRK; L configurable: NLSFB, LSFB, PLSFB, BLSFB, SLSBFA, ALSFB; L and threads configurable: NLSBF, LSBF, PLSBF, BLSBF, SLSBF, ALSBF | type tables |
| B | small: 4, 5, 5.5, and only 5.5 for the B and P types; L selectable: 6, 7, 8, 10, 12, 13, 14, 17, 19; the others also 5, 24, 27, 30, 32, without 5 in aluminum | size tables and notes |
| L | small and L selectable: the printed list of the B; the others: the range of the B in 0.5 mm steps, 0.1 mm with LKC; at least M x 2 + N x 2, or M x 3 + N x 3 with MD or ND | size tables, notes, Alterations |
| M, N | the last group only, both of them: the threads listed for the B; MD and ND in their place make the thread M x 3 and N x 3 deep, not at B 5 | p.2209 |
| LKC, LVC | the last two groups, one of them; LVC with L up to 200 | p.2209 Alterations |

Refused: everything else, with the near code when there is one, and the names NLSBRK, BLSBRK, ALSBRK (a dash in the type table) and SLSFB (printed as
SLSBFA). A code that lacks one hyphen is answered with the codes it stands for: `LSFB648` with `LSFB6-48`.

## misumi.stwn.external-ring

`{type}{No.}`, for example `STWS6` or `NETW2.5`. Source: MISUMI FA catalog 2019 US, p.2459.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | external retaining ring: STWN (spring steel), STWS (stainless steel); E-ring: NETW (spring steel), NETWS (stainless steel) | p.2459 type tables |
| No., STWN | 3 to 8, 10 to 26, 28, 29, 30, 32, 35, 40, 45, 50, 52, 60, 80 | p.2459 ring table |
| No., STWS | as STWN, without 3 | p.2459 ring table |
| No., NETW and NETWS | 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 9 | p.2459 E-ring table |

Refused: any other No. (the refusal names the printed list and the nearest codes). `STWN08` is answered with `STWN8`, `NETW2.0` with
`NETW2`, `STWS3` also with `STWN3`. The internal rings RTWN and RTWS are `misumi.rtwn.ring-and-pin`.

## misumi.gmsb.shoulder-screw

Listed L: `{type}{D}-{L}`, for example `GMSB10-50`, `LSMSB6.5-30`, `MSBY6-20`. Configurable: `{type}{D}-{L}-F{F}-M{M}`, for example
`HDSMSB6.5-30-F12-M5`, and `{type}{D}-{L}-{F}`, for example `FMSB4.5-30.5-4`. Source: MISUMI FA catalog 2019 US, pp.2414 and 2415.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, listed L | GMSB, SGMSB (g6), MSBH, SHMSB (h7); low head LMSB, LSMSB (e9), LMSBG, LSMSBG (g6), LMSBH, LSMSBH (h7); knurled disk MSBY (e9) | pp.2414 and 2415 type tables |
| type, configurable | GDMSB, GDSMSB (g6), HDMSB, HDSMSB (h7); low head FMSB, FSMSB (e9), FMSBG, FSMSBG (g6), FMSBH, FSMSBH (h7) | pp.2414 and 2415 type tables |
| D | 4, 4.5, 5, 5.5, 6, 6.5, 8, 10; the GMSB types 4, 5, 6, 8, 10, without MSBH4 and SHMSB10; MSBY 6, 8, 10 | pp.2414 and 2415 |
| L, listed | 5 mm steps from 10 to the end of the row; 25 and 30 of D4 and D5 for GMSB only; without asterisk for LMSB and LSMSB only; MSBY6 15, 20, MSBY8 and MSBY10 25 to 40 | pp.2414 and 2415 length tables |
| L, configurable | 0.1 mm steps from 10 to 40, 50 or 60 | pp.2414 and 2415 |
| F | GDMSB types: 0.5 mm steps in the range of the D; FMSB types: whole millimeters from M to 3 x M | pp.2414 and 2415 |
| M | GDMSB types only: D4 and 4.5: 3, 4; D5 and 5.5: 3, 4, 5; D6 and 6.5: 4, 5, 6; D8: 5, 6, 8; D10: 6, 8, 10 | p.2414 |

L + F is at most 46 (D4, 4.5), 47 (D5, 5.5), 59 (D6, 6.5), 70 (D8) or 72 (D10) mm for the GDMSB types, and 45, 46, 46, 47, 47, 59, 70, 72 mm
for the FMSB types in D order. Refused: everything else, with the nearest offered code where there is one (`SGMSB4-25` with `GMSB4-25`,
`LMSBG4.5-25` with `FMSBG4.5-25-6`). `GMSB1050` and `HDSMSB6.5-30-12-5` are answered with the code they stand for.

## misumi.bms.ball-plunger

`<type><M>`, for example `BSX8`, `BPRM10`, `BPCF8`, `BSZN6`, `BMPJ5` or `BPK4`. Source: MISUMI FA catalog 2019 US, pp.1748 and 1749.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, stainless | BMS, BSM, BSZF, BSX (metal ball, ultra light to extra heavy load); NBSS, NBSM, NBSZ, NBSX (plastic ball) | p.1748 type table |
| M, stainless | BSM, BSZF: 2, 3, 4, 5, 6, 8, 10, 12, 16; BMS, BSX: from 3; NBSS, NBSM, NBSZ, NBSX: from 4 | p.1748 size table and its asterisks |
| BPRM, BPRJ (roller) | M 5, 6, 8, 10, 12, 16 | p.1748 |
| BPCF, NPCF (load adjustable) | M 8, 10, 12 | p.1748 |
| BSMN, BSZN, BNMN, BNZN (plastic resin) | M 6, 8, 10 | p.1749 |
| BMPJ, BMSJ (fine thread) | M 3, 4, 5, 6, 8 | p.1749 |
| BPK (short) | M 3, 4, 5, 6, 8 | p.1749 |

Refused: any other M, with the printed list and the near code. NBSS3 carries the asterisk of the type, but its plastic ball has no printed
d and S. A leading zero is answered with the code without it. Nothing follows M: the page prints no lengths or alterations.

## misumi.jba.locating-bushing

Stock: `{type}{d}-{L}`, for example `JBAC12-10` or `JBH5-8`. Configurable: `{type}{D}-P{P}-L{L}`, for example `JBAF10-P4.00-L8.5`, flanged also with
`-RC` and `-TC{n}`: `JBHFM12-P8.00-L12.0-RC`. Source: MISUMI FA catalog 2019 US, pp.1680 to 1683.

| Field | Allowed values | Source |
| --- | --- | --- |
| stock type, straight | JBA, JBAN, JBAC (p6), JBAM, JBAMN, JBAMC (m6); thin wall JBAUP, JBAUNP, JBAUCP (p6), JBAU, JBAUN, JBAUC (m6) | p.1680 |
| stock type, flanged | JBH, JBHN, JBHC (p6), JBHM, JBHMN, JBHMC (m6); thin wall JBHUP, JBHUNP, JBHUCP (p6), JBHU, JBHUN, JBHUC (m6) | p.1682 |
| configurable type | JBAF, JBAFB, JBAFM, JBAFS, JBAFC, JBHF, JBHFB, JBHFM, JBHFS, JBHFC (m6), each also with P (p6) or H (h7) at the end | pp.1681, 1683 |
| d | 2 (not thin wall), 3, 4, 5, 6, 8, 10, 12, 13, 15, 16, 20, 25 | pp.1680, 1682 |
| L, stock | the lengths printed for the size, 5 to 35 | pp.1680, 1682 |
| D | 5 to 35 in 1 mm steps | pp.1681, 1683 |
| P | 0.01 mm steps in the range printed for D | pp.1681, 1683 |
| L, configurable | 0.1 mm steps in the range printed for D; L (flanged: L + T) at most P x 2.5 up to P 3.59 and P x 3.0 from P 3.60 | pp.1681, 1683 |
| RC | JBHF types, D 10 or more: the bore round at both ends | p.1683 Alterations |
| TC | JBHF types, D 12 or more: flange thickness 3 to T in 1 mm steps | p.1683 Alterations |

P is written with two decimals and L of a configurable type with one; `JBAF10-P4-L8.5` is read as `JBAF10-P4.00-L8.5`. Refused with the type that is
offered: a length marked * in JBAMC, JBAUN, JBHMC and JBHUC, and d 2 or d 13 in the types whose column has a dash. Refused besides: RS (the
size of its grooves is not printed), the JBHUF types (only in an older edition of p.1683), and JBAF types with h7, D 12 and P 7.99.

## misumi.bltb.spacer-block

`{type}{No.}-{A}-{B}[-NC]`, for example `BLTB4-38-25`, or `{type}{No.}-{A}-{B}-{X}[-NC]`, for example `FLTM6-78-35-30`. Source: MISUMI FA catalog 2019 US,
p.2228.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, standard | tapped BLTB, BLTM, BLTA; through holes BLHB, BLHM, BLHS | p.2228 type table |
| type, configurable | tapped FLTB, FLTM, FLTA, FLTS; through holes FLHB, FLHM, FLHA, FLHS | p.2228 type table |
| No. | 4, 5, 6, 8 | p.2228 size tables |
| A | standard: 32, 38, 60, 75, 100, 125; configurable: 32 to 125 in 1 mm steps | p.2228 |
| B | tapped 15 to 80; through holes 10 to 50 (No. 4, 5), 60 (No. 6) or 80 (No. 8); steps of 5 mm, configurable types 1 mm | p.2228 |
| X | configurable types only: from 6 (No. 4, 5), 7 (No. 6) or 8 (No. 8) to 35 in 1 mm steps, and A - 2 x X at least 16 | p.2228 |
| NC | tapped types: no taps on one side | p.2228 Alterations |

Refused: any other value, X on a standard type, a missing X on a configurable type, NC with through holes. BLTS and BLHA are dashes on the page and are not read.

## misumi.stn.stand-post

`{type}{D}-{L}[-MN|-MTC{M}]`, for example `STNUG12-250`, `STN8-100-MN` or `STNM20-300-MTC8`. Source: MISUMI FA catalog 2019 US, p.2230.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, solid | STN, STNM, MSTNM, GSTNM, STNUG | p.2230 type table |
| type, hollow | STA, STAM, MSTAM, GSTAM, SMSTAM | p.2230 type table |
| D | 6 (STNM, MSTNM, STNUG), 8 (solid types), 10, 12, 15, 20, 25, 30, 35, 40, 50 | p.2230 size table |
| L | 1 mm steps, from 30 to 100 up to 150 to 600 mm, printed per D | p.2230 size table |
| MN | no groove | p.2230 Alterations |
| MTC | solid types from D 8: M 3 to 16, two or three sizes per D, in the end away from the groove | p.2230 Alterations |

Refused: any other value (the refusal names the printed list or range), a type in a D whose cell is a dash, MTC on a hollow post or without its size, and
two alterations in one code. The rubber caps CAP of the same page are not made.

## misumi.wz.counterbored-washer

`{type}{D}-{T}`, `{type}{D}-{H}-{T}` or `{type}-D{D}-V{V}-P{P}-H{H}-T{T}[-TKC]`, for example `WZAS15-10`, `TWZAB10-3.5-10` or `FWZSC-D20-V10-P5-H5.5-T15`.
Source: MISUMI FA catalog 2019 US, pp.2316-2317.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, fixed T | WZAB, WZAM, WZAS, WZABH, WZAMH, WZASH: D 10 to 60 with two or three T each | p.2316 |
| type, T configurable | TWZAB, TWZAM, TWZAS, TWZSB, TWZSM, TWZSS: D 10 to 30, H 1 to 18, T 3 to 20, H + 2 <= T <= P x 8 | p.2316 |
| type, all configurable | FWZASS, FWZAC, FWZAB, FWZAM, FWZAA, FWZAAB, FWZAS, FWZACH, FWZABH, FWZAMH, FWZASK, FWZASKB, FWZASKM, FWZASH, FWZSC, FWZSB, FWZSM, FWZSS | p.2317 |
| D | 10 to 20 in 0.5 steps, 21 to 100 in 1 mm steps; the FWZS types up to 60 | p.2317 |
| V, P, H, T | 5 to 90, 3 to 88, 1 to 48, 3 to 50 in 0.5 steps, inside the printed wall conditions | p.2317 |
| TKC | T +-0.01; the standard FWZA types except FWZAAB, up to D 60 for FWZAA, FWZAS and FWZASH | p.2317 |

## misumi.wta.tapped-washer

`{type}{D}-{M}-{T}` or `{type}-D{D}-M{M}-T{T}[-WSC{width}]`, for example `WTAB12-6-5` or `FWTAS-D15-M6-T15-WSC10`. Source: MISUMI FA catalog 2019 US, p.2318.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, fixed T | WTAB, WTAM, WTAS: D 10 to 60 with the M and T of its row | p.2318 |
| type, T configurable | TWTAB, TWTAM, TWTAS: D 6 to 30 with the M of its row, T 3 (from D 12: 3.5) to 20 in 0.5 steps, at most M x 5 for M 2 | p.2318 |
| type, all configurable | FWTAC, FWTAB, FWTAM, FWTAA, FWTAAB, FWTAS | p.2318 |
| D | 6 to 20 in 0.5 steps, 21 to 100 in 1 mm steps, at least M + 4 | p.2318 |
| M, T | 2, 2.6, 3 to 30, each with its own range of T, 3 to 50 in 0.5 steps | p.2318 |
| WSC | two flats, whole mm from M + 4 to under D; D above 8, all configurable only | p.2318 |

## misumi.wsr.countersunk-washer

`{type}{D}-{T}` or `{type}-D{D}-V{V}-E{E}-T{T}[-TKC]`, for example `WSRM14-2.5` or `FWSRS-D17.5-V6.5-E3-T7.5`. Source: MISUMI FA catalog 2019 US, p.2319.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, fixed T | WSRB, WSRM, WSRS: D 14, 16, 20, 25, 30 with two or three T each | p.2319 |
| type, all configurable | FWSRC, FWSRB, FWSRM, FWSRA, FWSRS | p.2319 |
| D | 10 to 20 in 0.5 steps, 21 to 60 in 1 mm steps; (D - V)/2 - E is 2 or more | p.2319 |
| V | 2, 2.6, 3 to 30 in 0.5 steps | p.2319 |
| E, T | 2 to 10 in 0.5 steps, E at most T | p.2319 |
| TKC | T +-0.01, all configurable only | p.2319 |

## misumi.wba.screw-hole-washer

`{type}{D}-V{V}-Q{Q}-T{T}[-FC{depth}]`, for example `WBAB30-V8-Q18-T3` or `WBAS40-V10-Q25-T10-FC3`. Source: MISUMI FA catalog 2019 US, p.2319.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | WBAC, WBAB, WBAM, WBAA, WBAS | p.2319 |
| D | 20, 25, 30, 35, 40, 50, 60 | p.2319 |
| V, Q | the range printed for the D, in 0.5 steps; Q is V + d + 4 or more | p.2319 |
| T | 1 to 10 in 1 mm steps, from 2 for WBAA | p.2319 |
| FC | blind center hole, 2 to T - 2 in 1 mm steps, V 10 or more | p.2319 |

## misumi.tcl.flanged-collar

`{type}{V}-{D}-{L}` or `{type}-V{V}-D{D}-H{H}-T{T}-L{L}[-{alteration}]`, for example `TCLB10-20-60` or `FTCLB-V10.5-D20-H30-T4-L23.8-CC1.5`.
Source: MISUMI FA catalog 2019 US, pp.2330-2331.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, standard | TCLB, TCLM, TCLA, TCLSS: V 2 to 30 with the D of its row; L in 0.1 steps from 10 to 16, 50 or 100; flange D + 4 wide, 5 thick | p.2330 |
| type, standard grade | FTCLS, FTCLC, FTCLB, FTCLM, FTCLBB, FTCLA, FTCLAB, FTCLSS, FTCLCH, FTCLBH, FTCLMH, FTCLSK, FTCLSH | p.2330 |
| type, precision grade | FTCLMC, FTCLMB, FTCLMM, FTCMSH | p.2331 |
| V | 2, 2.6, 3 to 55 in 0.5 steps, inside the printed wall conditions; L is at most V x 8 | pp.2330-2331 |
| D, H | 4 to 20 in 0.5 steps, 21 to 60 in 1 mm steps; H in the range of the D, D + 2 or more | pp.2330-2331 |
| T, L | 1 to 20 in 1 mm steps (precision grade 0.5), at most L - 1 (FTCLBB L - 2); L 10 to 100 in 0.1 steps | pp.2330-2331 |
| alteration | TCB, TCC, TCD, TCE (standard grade), TSA to TSE (precision grade), VKC, CC in 0.5 steps under (D - V)/2 - 0.5; none for the standard, anodized and hardened types | p.2331 |

Refused although printed: VM, VMA, MC, WMC and SLC, which are not drawn, and two alterations in one code.

## misumi.fncl.metal-collar

`{type}-V{V}-D{D}-L{L}[-{alteration}]`, for example `FNCLB-V10.5-D19.5-L50.5` or `FNCLC-V10-D30-L40-WCC2.5`. Source: MISUMI FA catalog 2019 US, pp.2326-2327.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, standard grade | FNCL, FNCLC, FNCLB, FNCLM, FNCLR, FNCLBB, FNCA, FNCLA, FNCLAB, FNCLSS, FNCLSSR | p.2326 |
| type, precision grade | FAC, FACS, FABSC, FAMSC, FARSC, FNCAA, FAASC, FSASC, FSASCR (the last four up to D 60) | p.2326 |
| V | 2, 2.6, 3 to 90 in 0.5 steps, inside the printed wall conditions | p.2326 |
| D | 4 to 20 in 0.5 steps, 21 to 100 in 1 mm steps | p.2326 |
| L | 10 to 100 in 0.1 steps, at most V x 8; up to 64 for D up to 10 in the standard grade, up to 75 for FNCA, FNCLA and FNCLAB from D 76 | p.2326 |
| CC, WCC | chamfer on the outside at one end or both, 0.5 to 10 in 0.5 steps, under (D - V)/2 - 0.7 (D up to 16) or - 1 | p.2327 |
| CV, WCV | the same on the bore, from 1, D up to 20 | p.2327 |
| AC-Q, WAC-Q | taper at one end or both, 0.5 steps, Q 15, 20, 30 or 60 | p.2327 |
| VKC, DKC, HKC, VKC-DKC, VKC-HKC | tolerances of the bore and the outside | p.2327 |

Refused although printed: VM, VMA, MC, WMC and SLC, which are not drawn, and CVE, another bore, for which the page gives two step sizes and no V.

## misumi.snc.metal-collar

`{type}-{tolerance of D}{tolerance of V}-V{V}-D{D}-L{L}[-{alteration}]`, for example `SNCS-GH-V10-D25-L50.5` or `SNCS-GH-V10-D25-L50-LCB`. Source: MISUMI FA catalog 2019 US, pp.2328-2329.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SNCC, SNCB, SNCM, SNCS (standard grade), SNMC, SNMB, SNMM, SNMS (precision grade) | p.2328 |
| tolerance of D | G, H, N, X | p.2328 |
| tolerance of V | H, N, X | p.2328 |
| V | 3 to 58 in 0.5 steps, at most D - 2; with G or H at most D - 6 (D 9 to 30) or D - 12 (D 31 to 60) | p.2328 |
| D | 5 to 20 in 0.5 steps, 21 to 60 in 1 mm steps; with G or H from 9 | p.2328 |
| L | 10 to 100 in 0.5 steps, at most 64 for D up to 10 and at most V x 8 | p.2328-2329 |
| alteration | LCB, LCC, LCD, LCE (standard grade), LSB, LSC, LSD, LSE (precision grade): another tolerance of L | p.2329 |

## misumi.sws.metal-washer

`{type}-{tolerance of D}{tolerance of V}-D{D}-V{V}-T{T}[-{alteration}]`, for example `SWSC-GH-D10-V4-T1` or `SWMC-GH-D10-V4-T1-TSB`. Source: MISUMI FA catalog 2019 US, pp.2312-2313.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SWSC, SWSB, SWSM, SWSS (standard grade), SWMC, SWMB, SWMM, SWMS (precision grade) | p.2312 |
| tolerance of D | G, H, N, X | p.2312 |
| tolerance of V | H, N, X | p.2312 |
| V | 3 to 58 in 0.5 steps, at most D - 2; with G or H at most D - 6 (D 9 to 30) or D - 12 (D 31 to 60) | p.2312 |
| D | 5 to 20 in 0.5 steps, 21 to 60 in 1 mm steps; with G or H from 9 | p.2312 |
| T | 1 to 10 in 0.1 steps; from 3 in 304 stainless steel, from 2 with G or H and D 31 or more | p.2312-2313 |
| alteration | TCB, TCC, TCD, TCE (standard grade), TSB, TSC, TSD, TSE (precision grade): another tolerance of T | p.2313 |
| CC, WCC, CV, WCV | chamfer on the outside or on the bore, at one end or both, in 0.5 steps; D up to 20, 5 mm of T left, under (D - V)/2 - 0.7 (D up to 16) or - 1 | p.2313 |

Refused although printed: WVE, another bore in 0.1 mm steps; the page does not say which V goes with it.

## misumi.hptss6.sheet-bracket

`{type}[-SET]`, for example `HPTSS6` or `HPTLD6-50-SET`. Source: MISUMI FA catalog 2019 US, pp.2754 and 2755.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | steel: HPTSS6, HPTSSL6, HPTLS6, HPTLD6, HPTLD6-50, HPTCUL6, HPTTS6, HPTTD6, HPTPS6, HPTBS6, HPTBD6, HPTBD6-50, HPTBDW6, HPTGS6; stainless steel: SHPTSS6, SHPTSSL6, SHPTLS6, SHPTCUL6, SHPTTS6, SHPTBS6, SHPTBD6, SHPTBDW6 | part tables |
| SET | the screws and nuts for the part come with it; the shape is the same; not listed for HPTBDW6 and SHPTBDW6 | alteration tables of both pages |

Refused: HPTSD6, HPTLN6, HPTUL6 and HPTWUL6 with their stainless forms, because the page leaves out a size they need (the refusal names it);
the stainless forms the page does not list (the refusal names the steel part); SET on HPTBDW6 and SHPTBDW6; any other alteration.

## misumi.hptss8.sheet-bracket

`{type}[-SET]`, for example `HPTSS8` or `HPTLD8-50-SET`. Source: MISUMI FA catalog 2019 US, pp.2794, 2795, 2828 and 2829.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | steel: HPTSS8, HPTSSL8, HPTSS8-45, HPTSSL8-45, HPTLS8, HPTLD8, HPTLD8-45, HPTLD8-50, HPTCUL8, HPTBD8, HPTBDW8; stainless steel: SHPTSS8, SHPTSSL8, SHPTSS8-45, SHPTSSL8-45, SHPTLS8, SHPTCUL8 | part tables |
| SET | the screws and nuts for the part come with it; the shape is the same | alteration tables of pp.2794, 2795 and 2829 |

Refused: HPTSD8, HPTLN8, HPTUL8 and HPTWUL8 with their stainless, -45 and -50 forms, because the page leaves out a size they need (the refusal
names it); SHPTLD8, SHPTLD8-45, SHPTLD8-50 and SHPTBDW8, which the pages do not list; any other alteration. The other part numbers of p.2795 are read by
misumi.hptts8.sheet-bracket.

## misumi.hntl.long-nut

Without holes `{type}-{L}`, for example `HNTLF6-1800`. Configurable pitch `{type}-{L}-M{M}-N{N}-P{P}-{S}`, for example
`HNTLP6-200-M3-N10-P30-7`. Configurable hole positions `{type}-{L}-M{M}-XA{XA}[-XB{XB}][-XC{XC}][-XD{XD}][-XE{XE}]`, for example
`HNTLS6-1050-M5-XA20-XB105`. Source: MISUMI FA catalog 2019 US, p.2763.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, without holes | HNTLF6, SHNTLF6 (pre-assembly insertion), HNTALF6 (post-assembly) | type table |
| type, configurable pitch | HNTLP6, SHNTLP6, HNTALP6, SHNTALP6 | type table |
| type, configurable hole positions | HNTLS6, SHNTLS6, HNTALS6, SHNTALS6 | type table |
| L | HNTL types 50 to 2000, HNTAL types 50 to 1000, 1 mm steps | L columns |
| M | 3, 4, 5, 6 | M columns |
| N | 5 to L - 5 | Configurable Pitch |
| P | 2 x M to L - 2 x M | Configurable Pitch |
| S | 2 to 20; the last hole at most at L - 5 | Configurable Pitch |
| XA to XE | 5 to L - 5, one to five holes in rising order | Configurable Hole Positions |

Refused: the bars with a fixed length (HNTK6, HNTLG6, HNTK8, HNTLG8), whose flange height is not printed; the HNTL and HNTAL types that end in 8,
because pp.2803 and 2838 print different sections for the same part number; SHNTALF6, which is not listed.

## misumi.hfhl.aluminum-profile

`{type}{size}-{T}-{L}[-N{N}-{hole}-{hole}...]`, for example `HFHL3030-3-800` or `HFHC2040-2-90-N8-XA50-YA20-ZA20-ZB42`. Source: MISUMI FA catalog 2019
US, pp.2884 and 2885.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HFHL (angle), HFHC (channel), HFHF (flat bar), HFHQ (rectangular tube) | type columns |
| size | HFHL 1530, 2020, 2040, 2525, 2550, 3030, 4040, 5050, 6060, 7575, 100100, 150150; HFHC 1515, 1530, 2020, 2040, 2525, 2550; HFHF 10, 15, 20, 25, 30, 40, 50; HFHQ 1515, 1530, 2020, 2040, 2525, 2550, 3030, 3060, 4040, 4080, 5050 | A and B columns |
| T | the wall thicknesses printed for the size | T columns |
| L | 50 to 2000, 1 mm steps | L columns |
| N | 3, 4, 5, 6, 8; only 3, 4, 5 for a side of 15 and for HFHF10 | hole tables and their notes |
| hole | plane, letter, distance: XA42. Planes HFHL X, Y; HFHC X, Y, Z; HFHF Y; HFHQ X, Y, Z, Q. Letters A to E in order. Distance at least 5 + N/2 from both ends | Machining Plane drawings |

Refused: any other size, T, N or plane; N without a hole and a hole without N; planes or letters in another order; holes that would run into each other.

## misumi.hcbv.panel-bracket

`{type}[-SET]` or `{type}-{L}[-CTW45|-MH]`, for example `HCBV6-SET` or `HCBAL6-500-CTW45`. Source: MISUMI FA catalog 2019 US, pp.2899 and 2900.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, fixed sizes | HCBV5, HCBV6, HCBV8, HCBV8-45, SHCBV5, SHCBV6, SHCBV8, SHCBV8-45, HCBA6, HCBA6S, HCBA8, HCBAB6, HCBAB6S, HCBAB8 | part tables |
| SET | the screws and nuts for the part come with it; the shape is the same; fixed sizes only | alteration tables of both pages |
| type, cut to length | HCBAL6, HCBAL6S, HCBAL8 | drawing and examples of p.2900 |
| L | 50 to 2000, 1 mm steps | size table of HCBAL |
| alteration | CTW45 (both ends cut at 45 degrees) or MH (an M5 hole in the middle), one of them | alteration table of HCBAL |

Refused: HCBCV, SHCBCV, HCBR, HCBRB, HCBA5, HCBAB5, HCBAN6 and HCBAN8, because the page leaves out a size they need (the refusal names it); HCBAL5, a
misprint for HCBAL6; any other alteration.

## misumi.hblss8.bracket

`{type}[-{set}]` for the thin and block brackets, `{type}[-DC{diameter}]` for the plate brackets, for example `HBLSS8-45-SET` or `HBLPL6-5050-DC12`. Source:
MISUMI FA catalog 2019 US, pp.2748, 2749, 2786, 2787, 2788, 2824 and 2825.

| Field | Allowed values | Source |
| --- | --- | --- |
| thin type | HBLSS8, HBLSSB8, HBLSD8, HBLSS8-45, HBLSD8-45 | part tables |
| block type | HBLBL6, HBLBL8 | part tables |
| plate type | HBLPL6-5050, HBLPL6-6060, HBLPL8-8080 | part tables |
| set | SET, SST, SEU, SSU, SEP, SSP: screws and nuts come with it, the shape is the same; SEC on HBLSS8, HBLSSB8 and HBLSD8 only | alteration tables |
| DC | 10 to 20, 1 mm steps: a center hole of that diameter | alteration tables of the plates |

Refused: HBLSD8-P, because the places of its foot holes are not printed; HBLPL8-9090, because its printed lengths disagree; HBLPL6 and HBLPL8 without a printed
extrusion number; two set codes in one part number.

## misumi.hftank.anchor-stand

`{type}[-SET]`, for example `HFTANK6-3030-SET`. Source: MISUMI FA catalog 2019 US, p.2934.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, 4 anchor holes | HFTANK6-3030, HFTANK6-3060, HFTANK8-4040, HFTANK8-4080 | part table |
| type, 2 anchor holes | HFTANM6-3030, HFTANM6-3060, HFTANM8-4040, HFTANM8-4080 | part table |
| SET | the set screws come with the stand | alteration table |

HFTANK6, HFTANK8, HFTANM6 and HFTANM8 without a printed extrusion number are refused.

## misumi.lcsa.post-holder

`{type}-{D}`, for example `LCSA6-10`. Source: MISUMI FA catalog 2019 US, p.2914.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | LCSA5, LCSA6: post across the extrusion; LCSBN5, LCSBN6: post along it | part tables |
| D | 6, 8 or 10 on No. 5; 8, 10 or 12 on No. 6 | part tables |

LCSB5 and LCSB6 are refused with the present name, LCSBN5 and LCSBN6.

## misumi.hflank.anchor-stand

`{type}[-SET]`, for example `HFLANK6-3030-SET`. Source: MISUMI FA catalog 2019 US, p.2933.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, trivalent chromate | HFLANK6-3030, HFLANK6-3060, HFLANK8-4040, HFLANK8-4080 | part table |
| type, black oxide | HFLANB6-3030, HFLANB6-3060, HFLANB8-4040, HFLANB8-4080 | part table |
| SET | the screws and nuts come with the stand | alteration table |

HFLANK6, HFLANK8, HFLANB6 and HFLANB8 without a printed extrusion number are refused.

## misumi.hfafst.slider

`{type}{number}` in one word, for example `HFAFSTA6L`. Source: MISUMI FA catalog 2019 US, p.2909.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HFAFSTA: straight web; HFAFSTB: web with a T-shaped head | part table |
| number | 5, 6, 8; 5L, 6L, 8L: the long slider of the same section | part table |

Refused: the counterbored sliders HFAFSZA, HFAFSZB and HFBFSZB, because the step on their back has no printed width and length.

## misumi.rdoc.rod

`{type}{D}-{L}` or, for FRDOC and FRDOS, `{type}-D{D}-L{L}`, each optionally with `-MC{M}` or `-WMC{M}`: `RDOC15-700`, `FRDOC-D11-L113`, `RDOC20-535-MC8`.
Source: MISUMI FA catalog 2019 US, pp.2490 and 2491.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | RDOC, RDOB, RDOM, RDSS, RDSSB, RDSSM, RD435S, FRDOC (p.2490), RDOF, RDOS, RDOH, RDOA, RDOK, RD52A, RDOG, RDOT, FRDOS (p.2491) | type tables |
| D | the diameters listed for the type, 3 to 80; 6 to 30 in 1 mm steps for FRDOC and FRDOS | pp.2490, 2491 |
| L | 1 mm steps in the range printed for D | pp.2490, 2491 |
| MC, WMC | D 6 to 30: M3 to M16, the sizes printed for D | Part Number Alterations |

Refused: every other size, with the printed ones named, and a configurable code without its letters or hyphens.

## misumi.rdrc.hexagonal-rod

`{type}{B}-{L}`, optionally with `-MC{M}` or `-WMC{M}`: `RDRC10-300`, `RDRC19-535-MC8`. Source: MISUMI FA catalog 2019 US, p.2496.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | RDRC, RDRF, RDRS, RDRG, RDRA | p.2496 type table |
| B | 6, 7, 8, 10, 12, 13, 14, 17, 19, 24, 27, 30, 32 | p.2496 size table |
| L | 1 mm steps: 15 to 400 up to B 8, 25 to 600 up to B 13, 35 to 800 up to B 19, 65 to 1000 above | p.2496 size table |
| MC, WMC | M3 to M16, the sizes printed for B | Part Number Alterations |

Refused: every other size, with the printed ones named.

## misumi.piss.pipe

`{type}{D}-{V}-{L}`, optionally with `-LKC`, `-MC` or `-WMC`, and `PIPS{D}-{t}-{L}`: `PISS20-10-400`, `PISS20-8-400-MC`, `PIPS4-1-125`. Source: MISUMI FA catalog 2019 US, p.2497.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | PISS, PISK, PISN with V; PIPS with t | p.2497 type tables |
| D | 6 to 30, the sizes of the table; PIPS 3 to 30 | p.2497 size tables |
| V, t | the bores 3 to 25 or walls 1 to 6 printed for D | p.2497 size tables |
| L | 1 mm steps, 10 to 1000; PIPS up to 250, 500, 900 or 1000 by D | p.2497 size tables |
| LKC | L 100 to 500, not for PIPS | Part Number Alterations |
| MC, WMC | a tapped left end or both ends, the thread printed for D and V; L over 2M (MC) or 4M (WMC); not for PIPS or with LKC | Part Number Alterations |

Refused: MC and WMC where the table prints no thread, D25 with V 6 (not in the size tables), PIPS with t 0.5 (the printed chamfer takes the whole wall).

## misumi.spgcc.spring-washer

`{type}{H}-{D}-{N}` with a plain bore, `{type}{H}-{D}-{M}` tapped: `SPGCS20-9-6`, `SPGMC20-16-6`, `SPGRS25-20-12`.
Source: MISUMI FA catalog 2019 US, pp.2546 and 2547.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SPGCC, SPGCS, SPGCJ, SPGCK, SPGCM, SPGCW (N); SPGMC, SPGMS, SPGRC, SPGRS (M) | pp.2546, 2547 type tables |
| H | 8 to 30, the sizes printed for the type | pp.2546, 2547 |
| D | 1 mm steps in the range printed for H, at least 3 mm more than N or M | pp.2546, 2547 |
| N, M | N 3 to 16 or M4 to M16 (written without the letter), the sizes printed for H | pp.2546, 2547 |

Refused: `SPGCC-6-3`, an example on the page that lacks H.

## misumi.srbn.disk-spring

`{type}{D}-{load type}`: `SRBN22.5-A`. Source: MISUMI FA catalog 2019 US, p.2523.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SRBN, SSRBN | p.2523 type table |
| D | 8, 10, 12.5, 14, 16, 18, 20, 22.5, 25, 28, 31.5, 35.5, 40, 45, 50 | p.2523 size table |
| load type | A, B | p.2523 size table |

Refused: every other D, with the printed ones named.

## misumi.urws.urethane-washer

`{type}{D}-{V}-{T}` or `{type}-D{D}-V{V}-T{T}`: `URWL20-10-5`, `URFM-D19-V3-T4.5`. Source: MISUMI FA catalog 2019 US, pp.2570 and 2571.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, first form | URWS, URWH, URWM, URWL, UAWS, UAWH, UAWM, URHWH, UREWH, UREWM | type tables |
| type, second form | URFS, URFH, URFM, URFL, URFY, URFHE, URFME, URFLE, UAFSN, UAFH, UAFM, URHFH, VULFH, VULFM, UREFH, UREFM, URCES, URCEH, URCEM | type tables |
| D | 6 to 60, the sizes of the table; second form 6 to 100 in 1 mm steps, VULFH and VULFM to 45 | size tables |
| V | the holes printed for D; second form 0 (no hole) or 2 to 41, 10 to 70 or 20 to 80 by D, at most D - 4 | size tables |
| T | 1, 2, 3, 5 or 10 as printed for D; second form 1.0 to 10.0 in 0.5 mm steps, from 3.0 for VULFH and VULFM, from 5.0 for URCES, URCEH and URCEM | size tables and notes |

Refused: the adhesive types URWHS and URWMS.

## misumi.rgoc.precision-rod

`{type}{D}-{L}`, optionally with `-MC{M}`, `-WMC{M}` or `-LKC`: `RGOC15-700`, `RGOC20-535-MC8`, `RGOM18-200-LKC`. Source: MISUMI FA catalog 2019 US, p.2492.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | RGOC, RGOB, RGOM, RGOF, RGOS (h7), RGOCG, RGOFG (g6) | p.2492 type table |
| D | 3 to 20 in 1 mm steps, 25, 30 | p.2492 size table |
| L | 1 mm steps in the range printed for D, 10 to 1000 | p.2492 size table |
| MC, WMC | D 6 to 30: M3 to M16, the sizes printed for D | Part Number Alterations |
| LKC | L within 0.05 mm, not together with a tapped end | Part Number Alterations |

Refused: every other size, with the printed ones named.

## misumi.wrbn.rubber-washer

`{type}{D}-{V}-{T}` or `{type}-D{D}-V{V}-T{T}`: `WUNS20-10-5`, `WRBNA20-10-5`, `FWUNS-D19-V3-T5`. Source: MISUMI FA catalog 2019 US, p.2572.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, first form | WRBN, WRBC, WRBP, WUNS, WRBS, WRBA, WRBF, WRBR, WRBW, each also with A for adhesive | p.2572 type table |
| type, second form | the same nine without adhesive, with F in front | p.2572 type table |
| D | 6 to 60, the sizes of the table; second form 6 to 100 in 1 mm steps | p.2572 size tables |
| V | the holes printed for D; second form 0 (no hole) or 2 to 39, 10 to 70 or 20 to 80 by D, at most D - 6 | p.2572 size tables |
| T | 1, 2, 3 or 5 as printed for D; second form 1 to 10 in 1 mm steps | p.2572 size tables |

## misumi.mrs.mini-rod

`{type}{D}-{L}`, optionally with `-AC{length}`: `MRS1.2-60.0`, `MRS1.2-60.0-AC1.0`. Source: MISUMI FA catalog 2019 US, p.2493.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | MRS, MRSB, MRSM, MRSK, MRSD, MRSS, MRSG, MRSF, MRSC | p.2493 type table |
| D | 0.5 to 5.0 in 0.1 mm steps | p.2493 size table |
| L | 5.0 to 50.0, 60.0, 70.0, 75.0, 80.0, 90.0, 100.0 or 150.0 by D, in 0.1 mm steps | p.2493 size table |
| AC | 0.5 mm or more in 0.1 mm steps, D - 2(AC tan 15) at least 0.2 mm, shorter than L | Part Number Alterations |

Whole numbers get their decimal: `MRS2-60` is read as `MRS2.0-60.0`.

## misumi.sswa.washer

`SSWA{D}-{t}`: `SSWA15-2.0`. Source: MISUMI FA catalog 2019 US, p.2547.

| Field | Allowed values | Source |
| --- | --- | --- |
| D | 5, 7, 9, 11.5, 13, 15, 17, 19, 21, 24, 26, 29, 34, 39 | p.2547 size table |
| t | 1.0, 2.0, 3.0, 4.0, 5.0 | p.2547 size table |

Refused: every other size, with the printed ones named.

## misumi.wsgc.sponge-washer

`{type}{D}-{V}-{T}` or `{type}{T}-D{D}-V{V}`: `WSGPA15-6-5`, `WSGNA3-D12-V6`. Source: MISUMI FA catalog 2019 US, p.2573.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, first form | WSGC, WSGP, WSGB, WSEA, WSGA, WSGF, each also with A for adhesive | p.2573 type table |
| type, second form | WSGNC, WSGNP, WSGNB, WSEPA, WSGNA, WSGNF, each also with A for adhesive | p.2573 type table |
| D | 6 to 60, the sizes of the table; second form 10 to 100 in 1 mm steps, from 21 or 41 for T 10 | p.2573 size tables |
| V | the holes printed for D; second form 0 (no hole) or 5 to 80, at most D - 5 up to D 40 and D - 8 above | p.2573 size tables |
| T | 3, 5 or 10 as printed for D; second form 3, 5, 8, 10, for WSGNF and WSGNFA 2, 3, 5, 10 | p.2573 size tables |

## misumi.pxa.indexing-plunger

`{type}{size}`, for example `PXK16`, `PMXA6M` or `FPXR12L`; tapped nose types `{type}{M}-{S}`, for example `PXTAB10-5`. Source: MISUMI FA
catalog 2019 US, pp.1764 to 1767.

| Field | Allowed values | Source |
| --- | --- | --- |
| fine thread | PXA, PXK, PXYA, PXYK, SXPA, SXPK, SXYK with 10, 12, 16 | p.1764 |
| coarse thread | PMXA, PMXK, PMXYA, PMXYK with 6M, 8M, 10M, 12M | p.1764 |
| flanged | FPXA, FPXK, FPXY, FPXR with 8, 10, 12, 16, each also with L (long stroke) | p.1765 |
| tapped nose | PXTAB, PXTAS, PXTNB, PXTNS, PXTYB, PXTYS, PXTSB, PXTSS with M-S 10-5, 10-8, 12-6, 12-10, 16-7, 16-12 | p.1765 |
| short | aluminum knob PXSAN, PXSAS, PXSKN, PXSKS, PXRAN, PXRAS, PXRKN, PXRKS; plastic knob PXSA, PXSK, PXRA, PXRK; with 12, 16 | p.1766 |
| compact | PMXSB, PMXSM, PMXYSB, PMXYSM with 8, 10 | p.1767 |
| long | PXAL, PXKL, SXPAL, SXPKL with 8, 10, 12, 16, each also with L (long stroke) | p.1767 |

Refused: any other size (the refusal names the printed list), a tapped nose type without its stroke (answered with the codes it can stand
for), and SXYA (printed as a dash).

## misumi.bvf.bearing-cover

`{type}{No.}` for the covers of p.1058, for example `BVFCC10`; `{type}{V}[-FC{n}][-MXC][-NC]` for the plates of p.1059, for example
`BVFCM10-FC3-NC`. Source: MISUMI FA catalog 2019 US, pp.1058 and 1059.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | standard BVFCC, BVFCCM, BVFCCS; with seal BVFPC, BVFPCM, BVFPCS (p.1058); flat BVFCM, BVFCS (round), BVFS, BVFSM (square); with pilot BVICM, BVICA (round), BVIS, BVISM, BVISA (square) (p.1059) | type tables |
| No. | 10, 12, 15, 17, 20, 25, 30 | p.1058 size table |
| V | 4, 5, 6, 8, 10, 11, 12, 13, 15, 18, 20, 21, 23, 25, 26, 30, 32, 35, 40, 46, 47, 56, 64 | p.1059 size table |
| FC | blind V hole, 1 mm steps from 3 to T-1; p.1059 types | p.1059 Alterations |
| MXC | six mounting holes; round flange types of p.1059 | p.1059 Alterations |
| NC | mounting holes without counterbore; p.1059 types | p.1059 Alterations |

Refused: any other size or depth (the refusal names the printed list), alterations on the covers of p.1058, and MXC on a square flange. A code
that lacks a hyphen or has its alterations in another order is answered with the code it stands for.

## misumi.kncl.metal-collar

`{type}{V}-{D}-{L}` for the types of p.2324, for example `NCLB3-5-10.5`; `{type}-V{V}-D{D}-L{L}[-VKC]` for the hardened types of p.2325, for example
`FNCLCH-V10.5-D19.5-L50.5`. Source: MISUMI FA catalog 2019 US, pp.2324 and 2325.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, first form | KNCLB, KNCLM, KNCLSS (listed L); NCLC, NCLB, NCLM, NCLA, NCLSS (standard), ACSC, ABSC, AMSC, AASC, SASC (precision) | p.2324 type table |
| type, second form | NCLCH, NCLBH, NCLMH, NCLSSH, ASH, ASC, PASC, SASCH (listed V and D); FNCLCH, FNCLBH, FNCLMH, FNCSK, FNCSKB, FNCSKM, FNCLSH, FAS, FASC, FPASC, FASK, FASKB, FASKM, FSASCH (free V and D) | p.2325 type table |
| V-D | the pairs the size tables list; free: V 2, 2.6, 3-90 in 0.5 steps, D 4-20 in 0.5 steps and 21-100 in 1 mm steps, inside the wall limits; D to 75 for FNCSK, FNCSKB, FNCSKM and to 50 for the precision grade | pp.2324, 2325 |
| L | KNCL types 10, 12, 15, 20, 25, 30, 35; others 0.1 mm steps from 10 to 16 (V 2), 50 (V 3 to 6) or 100 | pp.2324, 2325 |
| VKC | bore tolerance H7: D 6-40, V 3 or more, L to 40 and to V x 4 (V under 5) or V x 3, D-V at least 3 to 6 by D | p.2325 |

The other page's spelling of a code and a missing hyphen are refused with the code they stand for.

## misumi.lcsr.flange-spacer

`{type}{nominal}-{T}`, for example `LCSR12-5`. Source: MISUMI FA catalog 2019 US, p.384.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | LCSR (round flange), LCSS (square flange), LCSC (compact flange) | p.384 type table |
| nominal | 6, 8, 10, 12, 13, 16, 20, 25, 30 | p.384 table |
| T | 1, 3, 5 | p.384 table |

Refused: any other nominal or T (the refusal names the printed list), and a code without T, which is answered with the three codes there are.

## misumi.lbs.bushing-spacer

`{type}{No.}-{L}[-{alteration}]`, for example `LBSA12-55` or `LBSA12-55-MC`. Source: MISUMI FA catalog 2019 US, p.384.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | LBS (carbon steel, black oxide), LBSA (aluminum alloy) | p.384 type table |
| No. | 3, 4, 5, 6, 8, 10, 12, 13, 16, 20, 25, 30, 35, 40, 50 | p.384 table |
| L | whole mm: 5 to 50 for No. 3 to 8, 10 to 100 for No. 10 to 25, 10 to 150 for No. 30 to 50 | p.384 table |
| alteration | MC (oil groove) | p.384 Part Number Alterations |

Refused: any other No., L or alteration, each with the printed list or range.

## misumi.lmst.fixing-plate

`LMST{dr}`, for example `LMST16`. Source: MISUMI FA catalog 2019 US, p.384.

| Field | Allowed values | Source |
| --- | --- | --- |
| dr | 5, 6, 8, 10, 12, 13, 16, 20, 25, 30 | p.384 table |

Refused: any other dr, with the printed list.

## misumi.tfzb.ptfe-bushing

`{type}{d}-{L}`, for example `TFZF12-15`. Source: MISUMI FA catalog 2019 US, p.464.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | TFZB (straight), TFZF (with shoulder) | p.464 |
| d | 3, 4, 5, 6, 8, 10, 12, 16, 20 | p.464 table |
| L | the two to four lengths printed for the bore, from 3 to 30 mm | p.464 table and Available Types |

Refused: any other d or L (the refusal names the printed list), and a code without L, which is answered with the lengths of its bore.

## misumi.jzb.resin-bushing

`{type}{d}-{L}`, for example `JZF12-15`. Source: MISUMI FA catalog 2019 US, p.463.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | JZB (straight), JZF (with shoulder) | p.463 |
| d | 3, 4, 5, 6, 8, 10, 12, 15, 16, 18, 20, 22, 25, 30, 35, 40, 50 | p.463 table |
| L | the two to six lengths printed for the type and bore, from 3 to 50 mm | p.463 table and Available Types |

Refused: any other d or L (the refusal names the printed list, and the other type where that one has the length), a code without L, and JZB22-25,
which the L column leaves out and the Available Types table marks.

## misumi.jzw.resin-washer

`JZW{No.}`, for example `JZW10`. Source: MISUMI FA catalog 2019 US, p.465.

| Field | Allowed values | Source |
| --- | --- | --- |
| No. | 8, 10, 12, 17, 21, 23 | p.465 table |

Refused: any other number; the refusal names the printed list.

## misumi.jfma.flanged-bushing

`{type}{d}`, for example `JFRA10`. Source: MISUMI FA catalog 2019 US, p.465.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | JFMA (round flange), JFRA (compact flange) | p.465 |
| d | 6, 8, 10, 12, 16 | p.465 table |

Refused: any other d; the refusal names the printed list.

## misumi.jiglx.centering-tool

`JIGLX{series}-{D}`, for example `JIGLX20-20`. Source: MISUMI FA catalog 2019 US, pp.528, 532, 536 and 540.

| Field | Allowed values | Source |
| --- | --- | --- |
| series | 20, 26, 30, 45 | one page each |
| D | 20 and 30 (series 20 and 26); 30, 36 and 38.1 (series 30); 30, 36 and 50 (series 45) | the table of the series |

Refused: any other series or D (the refusal names the printed list), and a code without D.

## misumi.sgcb.gib-cover

`SGCB{B}-{A}-{T}[-ZC]`, for example `SGCB40-50-5` or `SGCB50-60-9-ZC`. Source: MISUMI FA catalog 2019 US, p.737.

| Field | Allowed values | Source |
| --- | --- | --- |
| B | 40, 50, 60, 80 | p.737 table |
| A | B 40: 40, 50; B 50: 50, 60; B 60: 60, 80, 100; B 80: 80, 100, 120 | p.737 table |
| T | 5, 9, 12 | p.737 table |
| ZC | counterbored mounting holes; not with T 5 | p.737 Part Number Alterations |

Refused: everything else, with the printed list. A code that lacks one hyphen is answered with the code it stands for: `SGCB40-509` with `SGCB40-50-9`.

## misumi.sgra.gib

`{type}{B}-{A}-{S}[-SC{depth}|-NC]`, for example `SGRA40-50-12` or `SGRA80-100-25-SC10`. Source: MISUMI FA catalog 2019 US, p.737.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SGRA (counterbored from the back), SGRB (threads in the grooved face, two counterbored holes in the groove) | p.737 drawings |
| B | 40, 50, 60, 80 | p.737 table |
| A | B 40: 40, 50; B 50: 50, 60; B 60: 60, 80, 100; B 80: 80, 100, 120 | p.737 table |
| S | B 40: 12; B 50 and 60: 15, 20; B 80: 20, 25 | p.737 table |
| SC | groove depth in whole mm: 1 to 21 for B 50 and 60, 1 to 28 for B 80, not for B 40 | p.737 Part Number Alterations |
| NC | two dowel holes | p.737 Part Number Alterations |

Refused: everything else, and SC with NC in one code. A code that lacks one hyphen is answered with the code it stands for: `SGRA50-6015` with `SGRA50-60-15`.

## misumi.sgrmz.gib

`SGRMZ{B}-{T}-{A}`, for example `SGRMZ20-15-120`. Source: MISUMI FA catalog 2019 US, p.731.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SGRMZ | p.731 |
| B, T | 15 with 10, 20 with 15, 25 with 20, 30 with 25 | p.731 table |
| A | B 15: 40, 60, 80, 100, 120; B 20: 60, 80, 100, 120, 150, 200; B 25 and 30: 80, 100, 120, 150, 200 | p.731 table |

Refused: everything else. A code that lacks one hyphen is answered with the code it stands for: `SGRMZ20-15120` with `SGRMZ20-15-120`.

## misumi.grr.l-gib

`{type}{B}-{A}-{S}[-SC{depth}]`, for example `GRR20-100-10` or `GRR20-100-8-SC5`. Source: MISUMI FA catalog 2019 US, p.729.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | GRR, GRRN (dowel holes), GRRM, GRRMN (dowel holes), GRMZ (not B 12.5), GRRP (not B 12.5, nor 15-150, 25-250, 30-300) | p.729 table |
| B | 12.5, 15, 20, 25, 30 | p.729 table |
| A | B 12.5: 30, 40, 60, 80, 100, 120; B 15: 40, 60, 80, 100, 120, 150; B 20: 60, 80, 100, 120, 150, 200; B 25: 80, 100, 120, 150, 200, 250; B 30: 80, 100, 120, 150, 200, 300 | p.729 table |
| S | B 12.5 and 15: 5; B 20: 8, 10; B 25: 10, 12, 15; B 30: 12, 15, 20 | p.729 table |
| SC | relief depth in whole mm, 1 to T - 2 (8, 8, 13, 18, 23 for B 12.5 to 30) | p.729 Part Number Alterations |

Refused: everything else, and `GRRMG`, whose oil groove the page does not place for every A; the answer names the same part as `GRRM`. A code that
lacks one hyphen is answered with the code it stands for: `GRR20-1008` with `GRR20-100-8`.

## misumi.strl.slide-plate

`{type}{W}-{L}`, for example `STRLU30-150`. Source: MISUMI FA catalog 2019 US, p.733.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | STRL (10 thick, counterbored), STRLU (5, countersunk), STRLUP (5, counterbored, W 20 only), STRLT (3, countersunk, W 20 and 30 with L 30 to 60) | p.733 |
| W | 20, 30, 40, 50, 60, 80 | p.733 table |
| L | W 20 and 30: 30, 40, 50, 60, 80, 100, 120, 150, 200, 250, 300; W 40, 50, 60 and 80: from L = W, without the other values below 60 | p.733 table |

Refused: everything else. A code that lacks its hyphen is answered with the code it stands for: `STRLU30150` with `STRLU30-150`.

## misumi.sli.slide-block

`{type}-A{A}-B{B}-C{C}-T{T}-L{L}[-{alteration}]`, for example `SLI-A120-B50-C20-T10-L100-SS15-M5`. Source: MISUMI FA catalog 2019 US, p.732.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SLI (steel), SLD (hardened, nickel plated) | p.732 |
| A, B, C, T, L | 50 to 150, 20 to 80, 5 to 60, 5 to 15, 50 to 150, in 1 mm steps; B - T 5 to 60, A - 2C 20 or more, L 100 or less when C is over 15 | p.732 table and Machining Conditions |
| SS{n}-M{m} | one thread in the end | p.732 Part Number Alterations |
| SQ{n}-Y{n}-G{n}-M{m} | four threads in the end | p.732 Part Number Alterations |
| JD{n}-Y{n}-G{n}-M{m} | two threads in the top | p.732 Part Number Alterations |
| TM{n}-F{n} | two grooves in the bottom; TM and F 2 or more, TM + F at most A/2 - 2 | p.732 Part Number Alterations |
| M | 3, 4, 5, 6, 8, 10 | p.732 Part Number Alterations |

Refused: everything else; `JQ`, whose thread depth the page cuts off; two alterations in one code; holes that leave less than the printed wall of
0.8 mm (M3 to M5) or 1 mm (M6 to M10). A code that lacks one hyphen is answered with the code it stands for: `SLI-A120-B50-C20-T10L100` with
`SLI-A120-B50-C20-T10-L100`.

## misumi.grrf.l-gib

`{type}{B}-{T}-{S}-{A}-E{n}-F{n}[-G{n}[-H{n}]]`, for example `GRRF20-20-5-175-E8.0-F95.0-G160.0`. Source: MISUMI FA catalog 2019 US, p.730.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | GRRF, GRRMF (hardened, nickel plated), GRMZF (bronze) | p.730 |
| B, T, S | B 15: T 10, 15, S 5; B 20: T 15, 20, S 5, 8, 10; B 25: T 20, 25, S 8, 10, 15; B 30: T 25, 30, S 10, 15 | p.730 table and note |
| A | whole mm; B 15: 40 to 120; B 20: 60 to 200; B 25: 80 to 250; B 30: 100 to 250, GRMZF to 300; GRMZF without 96 to 99, 126 to 129, 166 to 169, 196 to 199, 251 to 254 | p.730 tables |
| E, F, G, H | hole axes from the left end in 0.5 mm steps, inside the printed range; how many there are follows from B and A | p.730 table |

Refused: everything else, and holes whose counterbores would run into each other or out of the end. A code that lacks one hyphen is answered with
the code it stands for: `GRRF20-20-5-175-E8.0F95.0-G160.0` with `GRRF20-20-5-175-E8.0-F95.0-G160.0`.

## misumi.utw.slide-plate

`UTW{W}-{L}`, for example `UTW75-100`. Source: MISUMI FA catalog 2019 US, p.735.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | UTW (5 mm thick, countersunk) | p.735 |
| W | 28, 38, 48, 75, 100 | p.735 table |
| L | W 28 and 38: 50, 75, 100, 150; W 48 and 75: 75, 100, 125, 150; W 100: 100, 125, 150 | p.735 table |

Refused: everything else. A code that lacks its hyphen is answered with the code it stands for: `UTW75100` with `UTW75-100`.

## misumi.grfz.slide-plate

`GRFZ-{A}-{B}-{T}` and `GRFZ{n}H-{A}-{B}-{T}-X{X}-Y{Y}-{screw}`, for example `GRFZ-150-50-1` and `GRFZ2H-100-50-1-X80-Y25-N5`. Source: MISUMI FA
catalog 2019 US, p.736.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | GRFZ (no holes), GRFZ2H, GRFZ4H, GRFZ6H | p.736 |
| A, B | whole mm; A 40 to 500, B 40 to 80 (T 1) or 40 to 100 (T 2.5), A not below B | p.736 tables |
| T | 1, 2.5 | p.736 tables |
| X | whole mm, hole to hole; 9 to 491 (6H: 245) and d + 5 to A - d - 5 (6H: A/2 - d/2 - 2.5) | p.736 table and notes |
| Y | whole mm; 2H: lower edge to the holes, 5 to 95 and d/2 + 2.5 to B - d/2 - 2.5; 4H, 6H: row to row, 9 to 90 and d + 5 to B - d - 5 | p.736 table and notes |
| screw | N3, N4, N5, N6, N8; P3 with T 2.5 (its d1 counts in the rules) | p.736 table and Hole Machining Details |

Refused: everything else. A code that lacks one hyphen is answered with the code it stands for: `GRFZ2H-100-50-1-X80Y25-N5` with
`GRFZ2H-100-50-1-X80-Y25-N5`.

## misumi.grpz.slide-plate

`GRPZ{holes}-{A}-{B}-{T}-{screw}`, for example `GRPZ4H-150-100-10-Z6`. Source: MISUMI FA catalog 2019 US, p.734.

| Field | Allowed values | Source |
| --- | --- | --- |
| holes | 2H, 3H, 2HA (lower left and upper right), 2HB (upper left and lower right), 4H, 6H | p.734 drawings |
| A | whole mm; 2H, 2HA, 2HB: 50 to 150; 3H: 151 to 200; 4H: 80 to 150; 6H: 150 to 200; not below B | p.734 table |
| B | whole mm; 2H, 3H: 28 to 80; 2HA, 2HB: 50 to 80; 4H: 50 to 100; 6H: 100 to 120 | p.734 table |
| T | 5, 10 | p.734 table |
| screw | T 5: P5 (3H, 6H: P6); T 10: P6 or Z6 (3H, 6H: P6 or Z8) | p.734 table |

Refused: everything else; also 2HA and 2HB with B 81 to 100 and 6H with B 121 to 150, for which the page prints the row distance with a condition that
contradicts itself. A code that lacks one hyphen is answered with the code it stands for: `GRPZ4H-150-10010-Z6` with `GRPZ4H-150-100-10-Z6`.

## misumi.fxaa.cantilever-shaft

`<type><No.>-<Y>-F<F>[-N<N>][-YKC][-WSC]`, for example `FXAA10-25-F18` or `PLXNAA12-15-F25-N12`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | standard FXAA, PFXAA, SFXAA, HFXAA (D from 6), FXNAA, PFXNAA, SFXNAA; stepped FXBA, PFXBA, SFXBA, PHFXBA (D from 6); hex LXAA, PLXAA, SLXAA, LXNAA, PLXNAA, SLXNAA | pp.914-915 |
| No. | the rows of the type's table | tables |
| Y, F | whole mm in the range of the row | tables |
| N | whole mm; required by the thread length configurable types (N in the type) and refused by the others | tables |
| options | YKC, WSC (not hex), each once | p.915 |

Refused: SET (the ring has no printed dimensions), and every other alteration.

## misumi.fxab.cantilever-shaft

`<type><No.>-<Y>-F<F>[-N<N>]-MA<size>[-YKC][-WSC]`, for example `FXAB10-25-F18-MA5` or `PLXNAB12-15-F25-N12-MA6`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | standard FXAB, PFXAB, SFXAB, PHFXAB, FXNAB, PFXNAB, SFXNAB; stepped FXBB, PFXBB, SFXBB; hex LXAB, PLXAB, SLXAB, LXNAB, PLXNAB, SLXNAB | pp.916-917 |
| No. | the rows of the type's table | tables |
| Y, F | whole mm in the range of the row, and Y + F at least the Table 1 value of MA | tables |
| N | whole mm; required by the thread length configurable types (N in the type) and refused by the others | tables |
| size | the MA sizes of the row | tables |
| options | YKC, WSC (not hex), each once | p.917 |

Refused: every other alteration.

## misumi.fxha.cantilever-shaft

`<type><No.>-<Y>-F<F>[-YKC][-WSC][-APC]`, for example `FXHA12-5-F15` or `PLXHA10-20-F35`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | standard FXHA, PFXHA, SFXHA; stepped FXJA, PFXJA, SFXJA; hex LXHA, PLXHA | pp.926-927 |
| No. | the rows of the type's table | tables |
| Y, F | whole mm in the range of the row | tables |
| options | YKC, WSC (not hex), APC (not where the alteration table names another tapped hole), each once | p.927 |

Refused: SET, FW, MM and YC, and APC on 8A or when the hole goes through, and every other alteration.

## misumi.fxhb.cantilever-shaft

`<type><No.>-<Y>-F<F>-MA<size>[-YKC][-WSC][-APC]`, for example `FXJB12-24-F18-MA6` or `FXHB25-50-F32-MA10-YKC-APC`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | standard FXHB, PFXHB, SFXHB, PHFXHB; stepped FXJB, PFXJB, SFXJB; hex LXHB, PLXHB, SLXHB | pp.928-929 |
| No. | the rows of the type's table | tables |
| Y, F | whole mm in the range of the row, and Y + F - MA x 2 at least the printed t | tables |
| size | the MA sizes of the row | tables |
| options | YKC, WSC (not hex), APC (not where the alteration table names another tapped hole), each once | p.929 |

Refused: the page's example FXHB20-17-F25-MA10 (its t is 22, the table asks for 25), and every other alteration.

## misumi.fxac.cantilever-shaft

`<type><No.>-<Y>-F<F>[-N<N>]-MA<size>[-YKC][-WSC]`, for example `FXAC12-25-F22-MA8` or `LXNAC10-30-F50-N10-MA6`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | standard FXAC, PFXAC, SFXAC, PHFXAC (D from 6), FXNAC, PFXNAC, SFXNAC; stepped FXBC, PFXBC, SFXBC; hex LXAC, PLXAC, SLXAC, LXNAC | pp.918-919 |
| No. | the rows of the type's table | tables |
| Y, F | whole mm in the range of the row | tables |
| N | whole mm; required by the thread length configurable types (N in the type) and refused by the others | tables |
| size | the sizes of the row; `MSC` in place of `MA` for fine thread; 15 and 25 are fine thread only, no fine thread 16 or 24 | tables |
| options | YKC, WSC (not hex), each once | p.919 |

Refused: every other alteration.

## misumi.fxcb.cantilever-shaft

`<type><No.>-<Y>-F<F>-G<G>[-N<N>]-MA<size>[-YKC][-WSC]`, for example `FXCB8-15-F25-G5-MA4` or `PFXNCB10-27-F10-G5-N10-MA5`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | standard FXCB, PFXCB, SFXCB, FXNCB, PFXNCB, SFXNCB; stepped FXDB, PFXDB, SFXDB; hex LXCB, PLXCB, SLXCB | pp.922-923 |
| No. | the rows of the type's table that show no dash for the type | tables |
| Y, F, G | whole mm in the range of the row, and Y + F at least the Table 1 value of MA | tables |
| N | whole mm; required by the thread length configurable types (N in the type) and refused by the others | tables |
| size | the MA sizes of the row | tables |
| options | YKC, WSC (not hex), each once | p.923 |

Refused: every other alteration.

## misumi.fxcc.cantilever-shaft

`<type><No.>-<Y>-F<F>-G<G>[-N<N>]-MA<size>[-YKC][-WSC]`, for example `FXCC8-15-F25-G5-MA5` or `PFXNCC10-27-F10-G5-N10-MA6`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | standard FXCC, PFXCC, SFXCC, FXNCC, PFXNCC, SFXNCC; stepped FXDC, PFXDC, SFXDC; hex LXCC, PLXCC, SLXCC | pp.924-925 |
| No. | the rows of the type's table that show no dash for the type | tables |
| Y, F, G | whole mm in the range of the row | tables |
| N | whole mm; required by the thread length configurable types (N in the type) and refused by the others | tables |
| size | the sizes of the row; `MSC` in place of `MA` for fine thread; 15 and 25 are fine thread only, no fine thread 16 or 24 | tables |
| options | YKC, WSC (not hex), each once | p.925 |

Refused: No. 5A of the standard type (printed with W 17 and H 13), and every other alteration.

## misumi.sfmrps.tension-shaft

Push `<type><D>-<L>-F<F>`, for example `SFMRPS20-250-F30`; pull `<type><D>-<L>-F<F>-T<T>`, for example `SFMRPL12-300-F15-T7`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | push NSFMRPS, SFMRPS, PSFMRPS, SSFMRPS (D from 8); pull NSFMRPL, SFMRPL, PSFMRPL, SSFMRPL (D from 8) | p.896 |
| D | 6, 8, 10, 12, 15, 20, 25, 30, 35 | p.896 |
| L, F, T | 0.1 mm steps in the range of the row, without a trailing zero; L + 2F at most the printed (Y); T only for the pull types | p.896 |

Refused: the alterations FC, WFC, SC, TA and TB.

## misumi.fxka.cantilever-shaft

`<type><No.>-<Y>-F<F>-G<G>[-N<N>][-YKC]`, for example `FXKA20A-20-F12-G8` or `PFXNLA12-15-F21-G5-N14`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | standard FXKA, PFXKA, SFXKA, FXNKA, PFXNKA, SFXNKA; stepped FXLA, PFXLA, SFXLA, FXNLA, PFXNLA, SFXNLA | p.936 |
| No. | 6, 8, 10, 12, 13, 15, 16, 18, 20, 20A, 22, 22A, 25, 25A, 30, 30A | p.936 |
| Y, F, G | whole mm in the range of the row | p.936 |
| N | whole mm; required by the thread length configurable types (N in the type) and refused by the others | p.936 |
| option | YKC, once | p.937 |

Refused: No. 17 (printed with B 22 and (C) 27.5), and the alterations SET, SC and MTC.

## misumi.fxkb.cantilever-shaft

`<type><No.>-<Y>-F<F>-G<G>[-N<N>]-MA<size>[-YKC]`, for example `FXKB20A-20-F12-G8-MA10` or `FXNKB12-15-F21-G5-N14-MA6`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | standard FXKB, PFXKB, SFXKB, FXNKB, PFXNKB, SFXNKB; stepped FXLB, PFXLB, SFXLB, FXNLB, PFXNLB, SFXNLB | p.936 |
| No. | 6, 8, 10, 12, 13, 15, 16, 18, 20, 20A, 22, 22A, 25, 25A, 30, 30A | p.936 |
| Y, F, G | whole mm in the range of the row, and Y + F at least the Table 1 value of MA | p.936 |
| N | whole mm; required by the thread length configurable types (N in the type) and refused by the others | p.936 |
| size | the MA sizes of the row | p.936 |
| option | YKC, once | p.937 |

Refused: No. 17 (printed with B 22 and (C) 27.5), and the alterations SC and MTC.

## misumi.fxfa.cantilever-shaft

`<type><No.>-<Y>-F<F>[-YKC][-APC]`, for example `FXFA12-27-F35` or `SFXEA20-30-F45-APC`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | round flange FXFA, PFXFA, SFXFA; compact flange FXEA, PFXEA, SFXEA | p.934 |
| No. | 6, 6A, 8, 8A, 10, 10A, 12, 13, 15, 16, 17, 18, 20, 22, 25, 30, 35, 40, 50; the compact types without the A sizes; SFXFA up to 30 | p.934 |
| Y, F | whole mm in the range of the row; Y counts from the mount face of the flange | p.934 |
| options | YKC, APC, each once | p.935 |

Refused: the alteration SET, and every other alteration.

## misumi.fxfb.cantilever-shaft

`<type><No.>-<Y>-F<F>-M<size>[-YKC][-APC]`, for example `FXFB10-30-F40-M4` or `SFXEB20-30-F45-M10-APC`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | round flange FXFB, PFXFB, SFXFB; compact flange FXEB, PFXEB, SFXEB | p.934 |
| No. | 6, 6A, 8, 8A, 10, 10A, 12, 13, 15, 16, 17, 18, 20, 22, 25, 30, 35, 40, 50; the compact types without the A sizes; SFXFB up to 30 | p.934 |
| Y, F | whole mm in the range of the row; Y counts from the mount face of the flange | p.934 |
| size | the M sizes of the row; M x 2 less than Y + F | p.934 |
| options | YKC, APC, each once | p.935 |

Refused: every other alteration.

## misumi.fxfc.cantilever-shaft

`<type><No.>-<Y>-F<F>-M<size> or -MSC<size>[-YKC][-APC]`, for example `PFXFC10-20-F40-MSC10-APC` or `FXFC20-30-F45-M12`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | round flange FXFC, PFXFC, SFXFC | p.935 |
| No. | 6, 6A, 8, 8A, 10, 10A, 12, 13, 15, 16, 17, 18, 20, 22, 25, 30, 35, 40, 50; SFXFC up to 30 | p.935 |
| Y, F | whole mm in the range of the row; Y counts from the mount face of the flange | p.935 |
| size | the M sizes of the row; `MSC` in place of `M` for fine thread; 15 and 25 are fine thread only, no fine thread 4, 5, 16 or 24 | p.935 |
| options | YKC, APC, each once | p.935 |

Refused: every other alteration.

## misumi.cmg.pivot-pin

`<type><D>-<L>`, for example `CMG8-30`; for the types with configurable L `<type><D>-<L>[-NC<N>]`, for example `CLGN15-120.3-NC3`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | L selectable CMG, CMGH, SCMG; L configurable CLGN, CLGHN, PCLGN, PCLGHN, GCLGN, SCLGN, SCLGHN | p.938 |
| D | selectable 3, 4, 5, 6, 8, 10, 12; configurable 3, 4, 5, 6, 8, 10, 12, 13, 14, 15, 16, 17, 18, 20, 22, 25 | p.938 |
| L | selectable: the lengths of the row; configurable: 0.1 mm steps in the range of the row, without a trailing zero | p.938 |
| NC | configurable types only, once: one of the values of the row | p.938 |

Refused: CMG3-16 and CMG4-18, which the page marks as not available; NC on the types with selectable L.

## misumi.cdg.pivot-pin

`<type><D>-<L>`, for example `CDG8-30`; for the types with configurable L `<type><D>-<L>[-NC<N>]`, for example `CCG15-120.3-NC3`.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | L selectable CDG, CDGH, SCDG; L configurable CCG, CCGH, PCCG, PCCGH, GCCG, SCCG, SCCGH, GSCCGH | p.939 |
| D | selectable 3, 4, 5, 6, 8, 10, 12; configurable 2, 3, 4, 5, 6, 8, 10, 12, 13, 14, 15, 16, 17, 18, 20, 22, 25 | p.939 |
| L | selectable: the lengths of the row; configurable: 0.1 mm steps in the range of the row, without a trailing zero | p.939 |
| NC | configurable types only, once: 0.1 mm steps in the range of the row | p.939 |

Refused: NC on the types with selectable L.
## misumi.jphu.height-pin

`{type}{No.}-{L}` or `{Z type}{No.}-{L}-{D}`, for example `JPHU3-10.00` or `JPHUZ5-10.00-20`. Source: MISUMI FA catalog 2019 US, p.1639.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | JPHU, BJPHU, HJPHU, SJPHU, CJPHU; with D in the code: JPHUZ, BJPHUZ, HJPHUZ, SJPHUZ, CJPHUZ | p.1639 material table |
| No. | 3, 4, 5, 6, 8 | p.1639 size tables |
| L | 0.01 mm steps: 6 to 15, 7 to 20, 8 to 20, 9 to 25, 11 to 30 mm for the No. in the same order | p.1639 size tables |
| D | Z types only, 1 mm steps: 10 to 15, 12 to 20, 15 to 20, 15 to 25, 18 to 30 mm | p.1639 D & L Configurable |

Refused: any other No., L or D (the refusal names the printed list or range), a D on a type without Z and a Z type without D.

## misumi.jpat.height-pin

`{type}{d}-{L}` or `{F type}{d}-{L}-{D}`, for example `JPAT8-15.00` or `JPATF8-15.00-12`. Source: MISUMI FA catalog 2019 US, p.1639.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | JPAT (d p6), JPAM (d m6); with D in the code: JPATF, JPAMF; each also with B, H, S or C in front | p.1639 type table |
| d | 3, 4, 5, 6, 8, 10, 12 | p.1639 size tables |
| L | 0.01 mm steps: d 3 to 5: 2 to 10 mm; d 6 and 8: 5 to 30 mm; d 10 and 12: 10 to 50 mm | p.1639 size tables |
| D | F types only, 1 mm steps, 5 to 30 mm and d < D < 5d | p.1639 D & L Configurable |

Refused: any other d, L or D (the refusal names the printed list or range), a D on a type without F and an F type without D.

## misumi.cmpa.centering-pin

`{type}-D{D}-P{P}-L{L}-B{B}` with an optional `-NTP`, for example `CMPA-D5.0-P7.0-L9.0-B1.5`. Source: MISUMI FA catalog 2019 US, p.1634.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | CMPA, BCMPA, SCMPA | p.1634 type table |
| P | 3.0 to 40.0 mm; it sets the size class (up to 10.0, 25.0, 40.0) | p.1634 size table |
| D | 2.0, 9.0 or 15.0 mm for the class, up to P - 1 | p.1634 size table and its note |
| L | 5.0 to 20.0 mm, at most 5 times D | p.1634 size table and its note |
| B | 1.0, 1.5 or 2.0 mm for the class, up to 20.0 mm and at most 5 times P | p.1634 size table and its note |
| NTP | tap in the head, D 6.0 mm or more; M3 to M8 follow from D | p.1634 Part Number Alterations |

All sizes in 0.1 mm steps. Refused: any size outside its range (the refusal names the range that applies) and NTP below D 6.0.

## misumi.lpsta.locating-pin

`{type}{tolerance}{D}-L{L}-E{E}-A{A}` with an optional `-MH`, or `{type}{tolerance}{D}-L{L}`, for example `LPSTAM6-L14.0-E2.5-A30` or
`LPSQAM6-L14.0`. Source: MISUMI FA catalog 2019 US, p.1612 and p.1613.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | tapered tip: LPSTA, tapped LPSTTA; spherical tip: LPSQA, tapped LPSQTA; each also with G, B, S, H or C in front | type tables |
| tolerance | M m6, P p6, G g6, H h7 | Tolerance Selection |
| D | 1, 2, 3, 4, 5, 6, 8, 10; tapped types 5, 6, 8, 10 | size tables |
| L | 0.1 mm steps; standard D 1: 3 to 10, D 2 and 3: 3 to 20, D 4: 3 to 25, D 5: 4 to 30, D 6, 8, 10: 5 to 40 mm; tapped D 5: 10 to 30, D 6: 10 to 40, D 8, 10: 15 to 40 mm | size tables |
| E | tapered tip only, 0.1 mm steps, 0.5 to 10.0 mm, and D - 2 E tan A at least 0.73 mm | p.1612 |
| A | tapered tip only: 15, 30, 45, 60 | p.1612 |
| MH | tapped hole in the tapered tip: D 6, 8, 10, tip at least the thread + 2 mm, L + E at least 12 mm (D 6) or 14 mm | p.1612 alterations |

Refused: any other value (the refusal names the list or the range that applies), and the printed alterations GDC, AC, DKM, DKP, DKG and DKH,
which are not modeled.

## misumi.sfst.locating-pin

`{type}-D{D}-L{L}`, `{type}-D{D}-L{L}-E{E}` or `{type}{tolerance}-D{D}-L{L}`, the last two with an optional `-CC`; for example `SPKS-D1-L5`,
`SXST-D1.5-L5.0-E1.0` or `SPPTP-D0.55-L5.0`. Source: MISUMI FA catalog 2019 US, p.1617.

| Field | Allowed values | Source |
| --- | --- | --- |
| type, L selectable | SFKT, SFKS, SPKT, SPKS, SXKT, SXKS | p.1617 type table |
| type, L configurable | SFST, SFSS, SFSXC, SPST, SPSS, SPSXC, SPSSG, SPSDG, STST, STSS, STSXC, SXST, SXSS, SXSXC | p.1617 type table |
| type, with a tolerance letter | SFFPT, SFPS, SFPXC, SPPT, SPPS, SPPXC, STPT, STPS, STPXC, SXFPT, SXFPS, SXFPXC, then P, Q, R or H | p.1617 type table |
| D | selectable 1, 1.5, 2, 3; configurable 1.0 to 3.0 in 0.1 mm steps; with a letter 0.50 to 3.00 in 0.01 mm steps, from 1.01 for all but SFFPT, SFPS, SPPT, SPPS | p.1617 |
| L | selectable: the printed lengths of the D; configurable 3.0 to 30.0 in 0.5 mm steps, with a letter in 0.1 mm steps; taper R (ST): L - 1 at least 1.85 D - 2.75 R | p.1617 |
| E | tapered types (SX) that are not selectable: 0.5 to 2.5 in 0.5 mm steps, at most D and L - 1 | p.1617 |
| CC | back chamfer 0.3 instead of 0.1; D 1.5 or more, not for the selectable types | p.1617 alterations |

Refused: any other value (the refusal names the list or the range that applies), and the printed alteration GDC, which is not modeled.

## misumi.jprm.tapped-height-pin

`{type}{B or D}-{L}`, or `{type}{D}-{L}-W{W}` with wrench flats, for example `JPRM8-20.00`, `JPHUF6-20.00` or `BJPHUW10-17.00-W8`. Source: MISUMI
FA catalog 2019 US, p.1640.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | hex JPRM, BJPRM, HJPRM; round JPHUF, BJPHUF, HJPHUF; with wrench flats JPHUW, BJPHUW, HJPHUW | p.1640 type tables |
| B (hex) | 8, 10, 13, 17, 19 | p.1640 |
| D (round) | 6, 8, 10, 12, 16, 20; with wrench flats 10, 12, 16, 20 | p.1640 |
| L | 0.01 mm steps; hex B 8 and 10: 16 to 50 mm, larger ones 22 to 50 mm; round D 6: 12 to 30, D 8: 16 to 30, D 10 and 12: 16 to 50, D 16 and 20: 22 to 50 mm | p.1640 |
| W | 1 mm steps; D 10: 8 to 9, D 12: 8 to 11, D 16: 11 to 15, D 20: 11 to 19 mm | p.1640 |

Refused: any other B, D, L or W (the refusal names the printed list or range), a W on a type without flats and JPHUW without a W.

## misumi.ipma.gripper-pin

`{type}{D}-P{P}-L{L}-B{B}`, `{type}{No.}-D{D}-L{L}` or `{type}{M}-D{D}-L{L}`, for example `IPMA8-P13.0-L9.0-B1.5`, `IPZA4-D17.0-L7.0` or
`IPTA4-D17.0-L7.0`. Source: MISUMI FA catalog 2019 US, p.1634.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | stepped IPMA, SIPMA; counterbored IPZA, SIPZA; tapped IPTA, SIPTA | p.1634 type table |
| stepped | D 5, 6, 8, 10, 12 with P 6 to 15, 7 to 20, 10 to 20, 12 to 25, 16 to 32 mm in the same order; L 5 to 10, B 1 to 10 mm | p.1634 |
| counterbored | No. 3: D 10 to 15, L 5 to 30; No. 4: D 10 to 32, L 6 to 30; No. 5: D 12 to 32, L 7 to 30 mm | p.1634 |
| tapped | M 3: D 10 to 20, M 4: D 10 to 32, M 5: D 12 to 32 mm; L 3 to 30 mm | p.1634 |

P, D, L and B in 0.1 mm steps. Refused: any other value; the refusal names the printed list or range.
## misumi.ani.nc-block

`ANI-{specification}`, for example `ANI-084`. Source: MISUMI FA catalog 2019 US, pp.1922 and 1923.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | ANI | p.1922 |
| specification, 3 holes | 080 to 083, 120 to 123 (25 series); 206 to 209, 216 to 219 (20 series) | p.1922 table |
| specification, 4 holes | 084 to 087, 126 to 129 (25 series); 201 to 204, 211 to 214, 384 to 387, 426 to 429 (20 series) | p.1923 table |

Refused: every other number. `ANI-80` is answered with `ANI-080`.

## misumi.anr.nc-block

`ANR-{specification}`, for example `ANR-140`. Source: MISUMI FA catalog 2019 US, pp.1927 to 1930.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | ANR | p.1927 |
| specification, holes through the thickness | 130 to 137, 600 to 607 (three holes); 140 to 147, 301 to 308, 440 to 447 (four holes) | pp.1927 and 1929 tables |
| specification, side holes | 230 to 233, 320 to 323 (three holes); 240 to 243, 311 to 314, 540 to 543 (four holes) | pp.1928 and 1930 tables |

Refused: every other number.

## misumi.anl.nc-block

`ANL-{specification}`, for example `ANL-104`. Source: MISUMI FA catalog 2019 US, pp.1924 to 1926.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | ANL | p.1924 |
| specification, holes through the short leg | 060 to 063, 100 to 103 (three holes); 066, 067, 106, 107 (four holes) | pp.1924 and 1925 tables |
| specification, one hole under the upright leg | 064, 065, 104, 105, 211, 212, 311, 312, 364, 365, 404, 405 | p.1926 table |

Refused: 215 to 218, 225 to 228, 221, 222, 366, 367, 406, 407, 411 and 412, which are printed without a size the solid needs (the refusal names it), and every
number the pages do not print.

## misumi.alb.l-wide-block

`ALB{specification}`, for example `ALB110M`; the pages write `ALB 110M`. Source: MISUMI FA catalog 2019 US, pp.1892 to 1894.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | ALB | p.1892 |
| specification, three holes | 100M to 103M, 570M to 573M | p.1892 tables |
| specification, four holes, standard | 115M, 116M, 415M, 416M, 531M, 532M | p.1893 tables |
| specification, four holes, opposite | 110M to 113M, 410M to 413M, 521M to 524M | p.1894 tables |

Refused: the inch blocks 100 to 103, 110 to 113, 115 and 116 (the refusal names the metric block). Other ALB numbers are not read.

## misumi.alb33.side-hole-block

`{type}{W}-T{T}-A{A}-B{B}-{hole}-{dowel}-{hole A}-{dowel A}`, for example `SALB33HS25-T17-A74-B62-M8-D8F-MA8-DA8F`. Source: MISUMI FA catalog 2019 US, pp.1895 to 1898.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | A-36 steel: ALB33HS, ALB33VS, ALB44HS, ALB44VS; 303/304 stainless steel: SALB33HS, SALB33VS, SALB44HS, SALB44VS | pp.1895 to 1898 type tables |
| W | 20, 25 | configurable tables |
| T | 10 to 20, 1 mm steps | configurable tables |
| A | 65 to 120 (33 types), 80 to 120 (44 types), 1 mm steps | configurable tables |
| B | 33HS 50 to 120; 33VS and 44HS 65 to 120; 44VS 80 to 120, or 85 to 120 with N9 or N11; 1 mm steps | configurable tables, footnote of p.1898 |
| hole, dowel (base) | N9, N11, M8, M10; D6F, D6H, D8F, D8H | Selection (1) |
| hole A, dowel A (upright leg) | NA9, NA11, MA8, MA10; DA6F, DA6H, DA8F, DA8H | Selection (2) |

Refused: B 50 of the 33VS types and B 65 of the 44VS types (printed, but the last base hole would lie under the upright leg without a printed depth), and every
size or selection the pages do not print.

## misumi.arl.rough-locator

`ARL-{specification}`, for example `ARL-075R` or `ARL-151RH`. Source: MISUMI FA catalog 2019 US, pp.1932, 1935 and 1936.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | ARL | p.1932 |
| specification, L bent toward the foot | 075R to 250R and 076R to 251R in steps of 25 | p.1932 table |
| specification, L bent away from the foot | 075L to 250L and 076L to 251L in steps of 25 | p.1935 table |
| specification, straight | 145, 170, 195, 220, 245, 270, 298, 320 and 146, 171, 196, 221, 246, 271, 299, 321 | p.1936 table |
| H at the end | case hardened, with every number above | the same tables |

Refused: the locators with a resin guide (P, LP and RP numbers of pp.1931, 1933 and 1934, not completely dimensioned) and every number the pages do not
print. `ARL-75R`, `ARL-075` and `ARL-295` are answered with the printed numbers.

## misumi.ach6.slotted-shim

`ACH{specification}`, for example `ACH610`. Source: MISUMI FA catalog 2019 US, p.1899.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | ACH | p.1899 |
| specification | 602 (0.25 mm), 605 (0.50 mm), 610 (1.00 mm), 620 (2.00 mm) | p.1899 table |

Refused: `ACH6` and `ACH6-KIT` (packs of seven shims, the refusal names the pieces) and every number the page does not print.

## misumi.hpsc.sensor-cam

`{type}{D}-{P}`, with `-{Z}` for HPSCZ and HPSCWZ, for example `HPSC40-6.35` or `HPSCZ50-9.5-180`. Source: MISUMI FA catalog 2019 US, p.2168.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HPSCN, HPSCWN (solid), HPSC, HPSCW (slit), HPSCZ, HPSCWZ (open sector) | p.2168 type table |
| D, P | 28: 5, 6, 8. 32: 3, 4, 5, 6, 6.35, 8. 40: 3, 4, 5, 6, 6.35, 8, 9.5, 10, 12. 45: 5, 6, 8, 10, 12, 15. 50: 4, 5, 6, 6.35, 8, 9.5, 10, 12, 15. 60: 6, 6.35, 8, 9.5, 10, 12, 15 | p.2168 size table |
| Z | 10 to 350 in whole degrees, HPSCZ and HPSCWZ only | p.2168 size table |

Refused: the alterations SC, PC and NC, an angle on the other types, and every size the page does not print.

## misumi.paal.aluminum-panel

`{type}-{A}-{B}-{T}`, for example `PAAL-600-400-1`.
Source: MISUMI FA catalog 2019 US, pp.3030-3031, Standard Type table.
Types: PAAL. A and B are whole millimeters in the per-type ranges in `data/types.csv`;
T is one of that type's selections in `data/sizes.csv`. No A/B ordering restriction is added.

PAALC diamond tread plates, pre-drilled types, countersinks, corner reliefs and all bending and hole-position alterations are not modeled.

## misumi.past.steel-panel

`{type}-{A}-{B}-{T}`, for example `PAST-600-400-1`.
Source: MISUMI FA catalog 2019 US, pp.3034-3035, Standard Type table.
Types: PAST. A and B are whole millimeters in the per-type ranges in `data/types.csv`;
T is one of that type's selections in `data/sizes.csv`. A must be at least B.

Pre-drilled types, countersinks, corner reliefs and hole-position alterations are not modeled.

## misumi.pasus.stainless-panel

`{type}-{A}-{B}-{T}`, for example `PASUS-600-400-0.8`.
Source: MISUMI FA catalog 2019 US, pp.3032-3033, Standard Type table.
Types: PASUS, PHSUS, PMSUS. A and B are whole millimeters in the per-type ranges in `data/types.csv`;
T is one of that type's selections in `data/sizes.csv`. A must be at least B.

Pre-drilled types, countersinks, corner reliefs and hole-position alterations are not modeled. Brush direction is not specified by the catalog.

## misumi.pbd.plywood-board

`{type}{T}-{A}-{B}[-S]`, for example `PBD12-600-400`.
Source: MISUMI FA catalog 2019 US, pp.3052-3053, Standard Type table.
Types: PBD, MPBD. A and B are whole millimeters in the per-type ranges in `data/types.csv`;
T is one of that type's selections in `data/sizes.csv`. No A/B ordering restriction is added.
The S suffix is required only for MPBD; PBD has no color suffix.
Rounded, notched and drilled shapes, four-corner cuts and edge chamfer alterations are not modeled.

## misumi.pya.pet-plate

`{type}-{A}-{B}-{T}`, for example `PYA-600-400-1`.
Source: MISUMI FA catalog 2019 US, pp.3074-3075, Standard Type table.
Types: PYA, PYBA, PYDA, PYTA, PYBTA, L-PYA, L-PYBA, L-PYDA, L-PYTA, L-PYBTA. A and B are whole millimeters in the per-type ranges in `data/types.csv`;
T is one of that type's selections in `data/sizes.csv`. A must be at least B.

Pre-drilled types, countersinks, keyholes, thread inserts, blind-joint notches, corner reliefs, corner radii and corner cuts are not modeled. Thin PYSH sheets use different ordering codes and are not offered here.

## misumi.hfpal.composite-cover

`{type}-{T}-{A}-{B}`, for example `HFPAL-3-600-400`.
Source: MISUMI FA catalog 2019 US, pp.3036-3037, Standard Type table.
Types: HFPAL, HFPALT, HFPSTW, HFPSTB, HFPSLW. A and B are whole millimeters in the per-type ranges in `data/types.csv`;
T is one of that type's selections in `data/sizes.csv`. A must be at least B.

HFPSLW is offered at nominal 5 mm thickness. The p.3036 accuracy panel prints +/-0.3 mm and the p.3037 characteristic table prints +/-0.5 mm; neither thickness tolerance is checked. HFPAPA and HFPAPB perforated types, pre-drilled types and hole-position alterations are not modeled.

## misumi.cmf.follower-bracket

`{type}{d}-{h}`, for example `CMFB6-25`. Source: MISUMI FA catalog 2019 US, p.1082.

Prefixes: `CMFB`, `CMF`, `CMFS`. d is 6, 8, 10 or 12. h is respectively 12–25, 15–30, 20–35 or 20–40, in whole millimeters. Mounting counterbores open on top; depth t is measured from that face.

Refused: other sizes, fractional length or height values, and unsupported options. Mounting counterbores d1 open on TOP, depth t measured from z=H. d2 continues through to the bottom. H=h+top. Unspecified edge breaks, material, roughness and finish are not checked; no follower or mounting hardware is included.

## misumi.cmfl.follower-bracket

`{type}{d}-{h}`, for example `CMFLB5-28`. Source: MISUMI FA catalog 2019 US, p.1082.

Prefixes: `CMFLB`, `CMFL`, `CMFLS`. d is 5, 6, 8, 10 or 12. h is respectively 17–28, 17–32, 20–38, 25–52 or 28–64, in whole millimeters. W1 locates the base holes from the rear plane.

Refused: other sizes, fractional length or height values, and unsupported options. Foot projects toward positive X, from the rear plane x=0. W1 is measured from that rear plane. H=h+top. Unspecified edge breaks, material, roughness and finish are not checked; no follower or mounting hardware is included.

## misumi.edc.shaft-end-cap

`{type}{D}`, for example `EDCB10`. Source: MISUMI FA catalog 2019 US, p.1056.

Prefixes: `EDCB`, `EDCM`, `EDCS`. D is 10, 12, 15, 17, 20, 25, 30, 35 or 40. No extra order options are printed. The recess faces right, its depth F measured from the right face.

Refused: other sizes, fractional length or height values, and unsupported options. Recess opens on the right (x=T); its floor is x=T-F. Ds is a reference rim diameter. R0.5max at the internal root is omitted. Surface roughness and finish are not checked; no screws are included.

## misumi.nlba.guide-strip

`NLBA{T}-{W}-{L}`, for example `NLBA5-25-1200`. S1: MISUMI 2019 US pp.1202–1203.

| Field | Offered values | Source |
| --- | --- | --- |
| T / W | 3: 10/15/20/25; 5: 15/20/25/30/35; 8 or 10: 20/25/30/35/40; 15: 25/30/35/40; 20: 30/35/40 | p.1202 No Hole Type table |
| L | 100–1800, whole millimeters | p.1202 No Hole Type table |

Only the no-hole series is claimed. Counterbored NLBB/NLBBF rails belong to other series.
Corner alterations are refused; no unprinted combinations or decimal lengths are offered.

## misumi.nll.rail-shield

`NLL{size}-{L}`, for example `NLL3-800`. S1: MISUMI 2019 US p.1204.

| Field | Offered values | Source |
| --- | --- | --- |
| size | 3 or 5; vertical wall 3 or 5 mm, full width 5 or 7 mm, full height 20 mm, top lip 2 mm | p.1204 NLL3 and NLL5 sections |
| L | 50–9900, whole millimeters | p.1204 length table |

Only these two L shields are claimed. Delivery in rolls and subsequent straightening are not modeled.

## misumi.fsrp.chute-plate

`FSRP{T}-{A}-{B}`, for example `FSRP0.8-300-200`. S1: MISUMI 2019 US pp.1206–1207.

| Field | Offered values | Source |
| --- | --- | --- |
| T | 0.8, 1.0, 1.5 | p.1207 Product Chute Thin Plates table |
| A | 50–800, whole millimeters | p.1207 table |
| B | 50–500 for A 50–200; 50–800 for A 201–800; whole millimeters | p.1207 merged B cells |

Folded and welded suffix types are refused; FSRP takes only T, A, and B.
The one-sided polished surface is +Z; finish and protective film are not modeled.

## misumi.sgl.guide-rail

`{type}N-{B}-{T}-{L}`, for example `SGLN-22-3-300` or `SGLMN-25-5-800`.
S1: MISUMI 2019 US p.1292; S2: the duplicate Guide Rails table on p.1205 agrees.

| Field | Offered values | Source |
| --- | --- | --- |
| type | SGL (black), SGLM (electroless nickel plating) | pp.1205 and 1292 type tables |
| N | no holes; 2H, 3H, 4H, and 5H are refused | pp.1205 and 1292 H columns |
| B | 22, 25, 32, 38 | pp.1205 and 1292 B columns |
| T | 3, 5, 6, 10 | pp.1205 and 1292 T columns |
| L | 50–1000, whole millimeters | pp.1205 and 1292 L columns |

N takes no hole positions. SGLL beside the drawing is absent from both ordering tables and is refused.

## misumi.cgl.angle-rail

`CGL-{L}`, for example `CGL-380`. S1: MISUMI 2019 US p.1293, Conveyor Guide Rails.

| Field | Offered values | Source |
| --- | --- | --- |
| L | 150–1000, 5 mm steps | p.1293 length table |

The section's full legs are 8 and 10 mm, thickness 1.5 mm. Both ends of each free leg have C2 tip cuts.
Bend radii have no printed size; they are omitted and never dimension-checked. No alterations are accepted.

## misumi.cgr.round-guide

`CGR-{L}`, for example `CGR-380`. S1: MISUMI 2019 US p.1293, Round Rod WorkGuide for Conveyors.

| Field | Offered values | Source |
| --- | --- | --- |
| L | 150–1000, 5 mm steps | p.1293 length table |

The rod is 12 mm in diameter. The drawing's `2-C` gives no chamfer size; those chamfers are omitted and declared gaps.
No decimal lengths, unprinted increments, or alterations are accepted.

The HIWIN CG design templates require the model letters after the size (CA/HA/CC/HC for blocks and sets, R/T for rails),
so that numeric-only MISUMI CGL/CGR lengths do not enter the HIWIN reader. This changes discovery only, with no dimensional change.

## misumi.thus.heat-shrink-tube

`THUS{nominal}`, where nominal is exactly `0.8`, `1.0`, `1.5` or `2.0` (2019 US p.1980).
The nominal label is separate from the unshrunk bore. Length is fixed at 20 mm and is not an ordering field.
Refused: nonlisted nominal labels, extra length fields and truncated decimal labels; `THUS1` suggests `THUS1.0`.

## misumi.bba.setup-plate

`BBA{M}-{A}-{B}` (2019 US p.2020). M is 4 or 6. The printed A/B pairs are 120/120, 150/150, 200/200,
120/200, 150/200, 120/300, 150/300 and 200/300; reversing A and B does not create an offered row.
Refused: every other thread size or rectangle, incomplete fields and extra alterations. A recognizable missing internal hyphen suggests the printed code.

## misumi.fcl.plain-pivot-pin

`{type}AA-D{D}-L{L}-DKC`, for example `FCLAA-D3-L20-DKC`. Source: MISUMI FA catalog 2019 US, p.951 (including DKC).

Prefixes: `FCL`, `FCLH`, `PFCL`, `PFCLH`, `GFCL`, `FCLS`, `FCLSH`, `GFCLSH`. D is 3 to 20 in whole millimeters. L is 5 to min(200, 20D), limited to 100 for D3 to D5, in 0.1 mm steps. Require DKC (h6); base g6 and all other end shapes are not modeled.

Refused: other sizes, length increments finer than 0.1 mm, and unsupported options. Only AA pins with DKC (h6) are offered; base g6 pins and ends B through H are not modeled. Optional centering holes, identification grooves and unspecified edge breaks are omitted. Nominal D is permitted by h6; its numeric tolerance band, roughness, hardness and finish are not checked.

## misumi.xplte.adapter-plate

`XPLTE{No.}`, No. 40 or 60 (2019 US p.2021). These are the 6 mm thick XY-stage adapter plates.
Refused: other sizes, letters in the size field and suffixes. XPLT codes belong to their separate family.

## misumi.xplt.adapter-plate

`XPLT{No.}`, No. 40, 60 or 80 (2019 US p.2022). These are the 8 mm thick adapter plates.
Refused: other sizes, letters and suffixes. XPLTE codes belong to their separate family.

## misumi.xjp.adapter-plate

`XJP{No.}`, No. 25, 36 or 40 (2019 US p.2030). No.25 has actual width 24.8 mm; ordering XJP24.8 is refused.
Other sizes and suffixes are refused. The secondary counterbores of XJP36 open on the opposite side.

## misumi.xppt.stage-base

`XPPT{No.}`, No. 1, 2 or 3 (2019 US p.2031). The central thread is M12x1, with the printed fine pitch.
Refused: other numbers, leading zeros and suffixes. Primary counterbores open on the opposite side for No.1 and on the displayed plan side for No.2/3.

## misumi.sfmkr.keyway-shaft

`{type}{D}-{L}-KA{KA}-A{A}`. Source: MISUMI 2019 US, pp.856-857. Common details: p.853.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SFMKR, NSFMKR, PSFMKR, SSFMKR | type table |
| D | 6, 8, 10, 12, 15, 20, 25, 30, 35 | size table; stainless exclusions apply |
| L | Printed range of its D row, in 0.1 mm steps | size and availability tables |
| KA, A | Whole millimeters, nominal b <= A <= 100; closed keyway clear of bevels | keyway table and longitudinal view |

Refused: extra or end-open keyways, all alterations, supplied retaining rings, unavailable stainless sizes, and unprinted sizes or increments. See the generator README for source conflicts. No SolidCraft build or proof has been performed.

## misumi.sfhkr.keyway-shaft

`{type}{D}-{L}-KA{KA}-A{A}`. Source: MISUMI 2019 US, pp.856-857. Common details: p.853.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SFHKR, NSFHKR, PSFHKR, SSFHKR | type table |
| D | 6, 8, 10, 12, 15, 17, 20, 25, 30, 35, 40, 50 | size table; stainless exclusions apply |
| L | Printed range of its D row, in 0.1 mm steps | size and availability tables |
| KA, A | Whole millimeters, nominal b <= A <= 100; closed keyway clear of bevels | keyway table and longitudinal view |

Refused: extra or end-open keyways, all alterations, supplied retaining rings, unavailable stainless sizes, and unprinted sizes or increments. See the generator README for source conflicts. No SolidCraft build or proof has been performed.

## misumi.sfgkr.keyway-shaft

`{type}{D}-{L}-KA{KA}-A{A}`. Source: MISUMI 2019 US, pp.856-857. Common details: p.853.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SFGKR, NSFGKR, PSFGKR, SSFGKR | type table |
| D | 6, 8, 10, 12, 13, 15, 16, 17, 18, 20, 22, 25, 30, 35, 40, 50 | size table; stainless exclusions apply |
| L | Printed range of its D row, in 0.1 mm steps | size and availability tables |
| KA, A | Whole millimeters, nominal b <= A <= 100; closed keyway clear of bevels | keyway table and longitudinal view |

Refused: extra or end-open keyways, all alterations, supplied retaining rings, unavailable stainless sizes, and unprinted sizes or increments. See the generator README for source conflicts. No SolidCraft build or proof has been performed.

## misumi.sfmkrr.grooved-keyway-shaft

`{type}{D}-{L}-F{F}-S{S}-KA{KA}-A{A}`. Source: MISUMI 2019 US, pp.860-861. Common details: p.853.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SFMKRR, NSFMKRR, PSFMKRR, SSFMKRR | type table |
| D | 6, 8, 10, 12, 15, 20, 25, 30, 35 | size table; stainless exclusions apply |
| L | Printed range of its D row, in 0.1 mm steps | size and availability tables |
| F, S | D-row minimum to 150, whole millimeters; locate the inner groove walls | size table and longitudinal view |
| KA, A | Whole millimeters, nominal b <= A <= 100; closed keyway clear of bevels and groove walls | keyway table and longitudinal view |

Refused: extra or end-open keyways, all alterations, supplied retaining rings, unavailable stainless sizes, and unprinted sizes or increments. See the generator README for source conflicts. No SolidCraft build or proof has been performed.

## misumi.sfhkrr.grooved-keyway-shaft

`{type}{D}-{L}-F{F}-S{S}-KA{KA}-A{A}`. Source: MISUMI 2019 US, pp.860-861. Common details: p.853.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SFHKRR, NSFHKRR, PSFHKRR, SSFHKRR | type table |
| D | 6, 8, 10, 12, 15, 17, 20, 25, 30, 35, 40, 50 | size table; stainless exclusions apply |
| L | Printed range of its D row, in 0.1 mm steps | size and availability tables |
| F, S | D-row minimum to 150, whole millimeters; locate the inner groove walls | size table and longitudinal view |
| KA, A | Whole millimeters, nominal b <= A <= 100; closed keyway clear of bevels and groove walls | keyway table and longitudinal view |

Refused: extra or end-open keyways, all alterations, supplied retaining rings, unavailable stainless sizes, and unprinted sizes or increments. See the generator README for source conflicts. No SolidCraft build or proof has been performed.

## misumi.sfgkrr.grooved-keyway-shaft

`{type}{D}-{L}-F{F}-S{S}-KA{KA}-A{A}`. Source: MISUMI 2019 US, pp.860-861. Common details: p.853.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | SFGKRR, NSFGKRR, PSFGKRR, SSFGKRR | type table |
| D | 6, 8, 10, 12, 13, 15, 16, 17, 18, 20, 22, 25, 30, 35, 40, 50 | size table; stainless exclusions apply |
| L | Printed range of its D row, in 0.1 mm steps | size and availability tables |
| F, S | D-row minimum to 150, whole millimeters; locate the inner groove walls | size table and longitudinal view |
| KA, A | Whole millimeters, nominal b <= A <= 100; closed keyway clear of bevels and groove walls | keyway table and longitudinal view |

Refused: extra or end-open keyways, all alterations, supplied retaining rings, unavailable stainless sizes, and unprinted sizes or increments. See the generator README for source conflicts. No SolidCraft build or proof has been performed.

## misumi.rfc.roller-follower-pin

`{type}{D}-{L}`, for example `RFC5-30`. Source: MISUMI FA catalog 2019 US, p.1086.

Prefixes: `RFC`, `RFCS`. D is 5, 6, 8, 10, 12, 15, 17 or 20. L is respectively 20–44, 22–46, 22–47, 25–48, 25–48, 25–52, 25–58 or 25–68, in whole millimeters. L spans the inner walls of the two grooves; overall length is L + 2M. M includes groove width m and locates the inboard wall from its own end.

Refused: other sizes, fractional length values, and unsupported options. L spans the two inner groove walls; overall length is L + 2M. M runs from each end face to the inner groove wall and includes width m. Shaft uses the middle of the printed g6 limits. Groove d and m use their printed nominal values. Undimensioned end chamfers are omitted. Material and roughness are not checked; retaining rings are not included.

## misumi.rfs.roller-follower-pin

`{type}{D}-{L}`, for example `RFS5-30`. Source: MISUMI FA catalog 2019 US, p.1086.

Prefixes: `RFS`, `RFSS`. D is 5, 6, 8, 10, 12, 15, 17 or 20. L is respectively 20–44, 22–46, 22–47, 25–48, 25–48, 25–52, 25–58 or 25–68, in whole millimeters. L spans the inner flange face to the inner groove wall; overall length is T + L + M. M includes groove width m and locates the right groove inboard wall from the right end.

Refused: other sizes, fractional length values, and unsupported options. Flange is at LEFT, x=0..T. L spans the inner flange face to the inner groove wall; overall length is T + L + M. M runs from the right end face to the inner groove wall and includes width m. Root R0.3 or less is omitted. Shaft uses the middle of the printed g6 limits. Groove d and m use their printed nominal values. Undimensioned end chamfers are omitted. Material and roughness are not checked; retaining rings are not included.

## misumi.bvgh.v-guide

`{type}{No.}` for a wheel, `{type}{No.}-{specification}` for a bushing and `{type}{No.}-[MTC]{L}` for a track or a set, for example `BVGH3`, `BVGBS1-E`,
`BVGTNL1-640`, `BVGTNL1-MTC740`, `BVGUR25-90` or `BVGU25-840`. Source: MISUMI FA catalog 2019 US, pp.724 and 725.

| Field | Allowed values | Source |
| --- | --- | --- |
| type (wheel) | BVGH (bearing steel), BVGHS (stainless steel, rubber seal), BVGHT (stainless steel, to 260 C) | p.724 type table |
| type (bushing) | BVGBS | p.725 |
| type (track) | single-sided: BVGTNL (carbon steel), BVGTNSL (stainless steel); double-sided: BVGUR (carbon steel, black oxide), BVGURS (stainless steel) | p.725 type tables |
| type (set) | BVGU (rail with one carriage), BV2GU (rail with two carriages) | p.724 |
| No. | wheels, bushings and single-sided tracks: 1, 2, 3; double-sided tracks: 25, 44; sets: 25, 25L, 44 | pp.724, 725 |
| specification | C (fixed) or E (eccentric) | p.725 |
| L | 50 mm steps from 90 mm: to 1790 for the single-sided tracks, to 1740 for the double-sided tracks and the sets; BV2GU from 140 (No. 25) or 240 (No. 25L and 44) | pp.724, 725 |
| MTC | before L, BVGTNL only: electroless nickel plating | p.725 Alteration |

Refused: any other No., specification or L (the refusal names the printed list, range or both neighbors), MTC on any other type, and the shortest BV2GU
rails, on which the wheels of two carriages do not all stand. A code that lacks its hyphen, L or specification is answered with the right code.
