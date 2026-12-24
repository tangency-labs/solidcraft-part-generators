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

## misumi.cfu.cam-follower

`{type}{d}-{D}`, for example `CFUR10-22`. Source: MISUMI FA catalog 2019 US, pp.1070 and 1071.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | crowned outer ring: CFUR, CFURS, CFURC (with seal), CFU, CFUS (without); flat: CFFR, CFFRS, CFFRC (with seal), CFR, CFRS (without) | p.1070 type tables |
| d-D | 5-13, 6-16, 8-19, 10-22, 10-26 | p.1070 size tables |

Refused: any other d or D (with the printed list), CFUC and CFRC (the low dust form is printed with a seal only), and d 12 and above,
which p.1071 changed to new part types (named in the refusal, not modeled).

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

## misumi.sbpp.set-screw

`{type}{M}-{L}` for a screw, `{type}{M}` for a crush pad, for example `SBPP10-50`, `CBPP3-10` or `SEPN5`. Source: MISUMI FA catalog
2019 US, p.2410.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | set screws SBPP, SBCP, SBCT and stainless SBPPS, SBCPS, SBCTS; cap set screws CBPP, CBCP, CBPPS, CBCPS; pads SEPN, SEPNS, PACK-SEPN, PACK-SEPNS | p.2410 |
| M | set screws 3 to 12 (SBCT and SBCTS from 5); cap set screws 3 to 8; pads 3 to 12 (SEPNS 3 to 6) | p.2410 |
| L | the listed lengths of the size; those in parentheses for SBPP and SBCP only | p.2410 |

Refused: any M or L the page does not list for the type (the refusal names the printed list). A missing hyphen is answered with the code.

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

## misumi.hblts845.extruded-bracket

`{type}[-{alteration}]`, for example `HBLTSW8` or `HBLTD8-45-C`. Source: MISUMI FA catalog 2019 US, pp.2820 and 2821.

| Field | Allowed values | Source |
| --- | --- | --- |
| type | HBLTSW8, HBLDSWT8-45, HBLTS845-6L, HBLTS845-6R, NBLTD8-45, HBLTD8-45, HBLUD8-45 | pp.2820 and 2821 part tables |
| alteration | one of SET, SST, SEU, SSU, SEP, SSP, SEC on HBLDSWT8-45, NBLTD8-45, HBLTD8-45 and HBLUD8-45; C on HBLTD8-45 and HBLUD8-45 | pp.2820 and 2821 alteration tables |

Refused: a code without its hand or without `-45` (the refusal gives the code meant), HBLDSWT8-45-C, any other alteration, and
HBLTDW8-45 and HBLUDW8-45, which this generator does not make.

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
