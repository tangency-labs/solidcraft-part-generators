# Voron coverage

Which off-the-shelf mechanical parts in the Voron printers' bills of materials this library can build. The list is a work plan:
families are added in the order of the "Next families" table, one family per pull request, and each pull request names the rows it covers.

## Where the rows come from

- **Builds:** Voron V0.2, Voron 2.4, Voron Trident, Voron Switchwire and Voron Legacy.
- **Source:** the bills of materials that the configurators on vorondesign.com generate. Each printer's page loads its
  list as a script (`js/bom_<printer>.js`), and the configurator adds the parts sized by the frame (`js/configurator_<printer>.js`).
  Read on 2026-12-18.
- **Kept:** fasteners, motion parts, frame parts and other mechanical parts bought ready-made.
- **Left out:** electronics, cables, wiring, panels, build plates and heaters, tapes, glues and greases, PTFE and Bowden tube,
  cable chains, the extruder kit, and printed parts.
- **Merged:** the same part spelled differently in different lists is one row (for example "M3 Hexnut" and "M3 Nut").
- **Sizes:** a row with a fixed size in the list keeps it. A part sized by the frame (rails, extrusions, belts) is one row
  "cut to length".

## LDO rails

LDO Motors' Voron kits ship stainless SLR rails. `ldo.mgn.rail-set` builds them from LDO's MGN9 and MGN12 drawings, rev. A.

| LDO rail | Used in | This library |
|---|---|---|
| SLR12H-1R-…Z1 (X axis) | V2.4, Trident | `ldo.mgn.rail-set` |
| SLR9H-1R-…Z0 (Y and Z axes) | V2.4, Trident | `ldo.mgn.rail-set` |
| SLR7H-1R-150Z0 | V0.2 | not yet: the cited LDO drawings cover MGN9 and MGN12 only |

The generic BOM rows for the same rails are in the table below, together with HIWIN's MGN rails.

## Rows

| BOM item | Builds using it | This library |
|---|---|---|
| GT2 20T pulley, 5 mm bore, 6 mm wide | V0.2, V2.4, Trident, Switchwire, Legacy | `misumi.gpa.timing-pulley` (GPA20GT2060-A-H5) |
| GT2 open belt, 6 mm wide (cut to length) | V0.2, V2.4, Trident, Switchwire, Legacy | not yet: MISUMI US prints 2GT only as closed GBN belts, its open-end belts are T5, T10, L, H, S5M, S8M and AT; the closed belt is `misumi.gbn.belt-2gt` (`GBN188-2GT-60`); SDP/SI (second pass) lists GT2 open-end belts only on shop pages behind a browser challenge, and its readable belting table prints no thickness |
| M2x10 self-tapping screw | V0.2, V2.4, Trident, Switchwire, Legacy | not yet |
| M3 heat-set insert (M3x5x4) | V0.2, V2.4, Trident, Switchwire, Legacy | not yet: no reachable maker table |
| 6x3 mm round neodymium magnet | V0.2, V2.4, Trident, Switchwire | not yet |
| F695 Bearing | V2.4, Trident, Switchwire, Legacy | `misumi.brg.ball-bearing` (`FL695ZZ`: 5 x 13 x 4, flange 15 x 1; MISUMI's name for the flanged 695) |
| M3x12 SHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (CB3-12) |
| M3x16 SHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (CB3-16) |
| M3x20 SHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (CB3-20) |
| M3x30 SHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (CB3-30) |
| M3x40 SHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (CB3-40) |
| M3x8 SHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (CB3-8) |
| M5x10 BHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (BCB5-10) |
| M5x16 BHCS | V2.4, Trident, Switchwire, Legacy | not yet: not a length on the MISUMI US page of `misumi.cb.cap-screw` |
| M5x30 BHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (BCB5-30) |
| Bowden coupler / fitting | V0.2, V2.4, Legacy | not yet |
| M3 hex nut | V0.2, V2.4, Switchwire | `misumi.lbnr.nut-washer-shim` (`LBNR3`) |
| M3x25 SHCS | V2.4, Trident, Switchwire | `misumi.cb.cap-screw` (CB3-25) |
| M3x50 SHCS | V2.4, Trident, Switchwire | `misumi.cb.cap-screw` (CB3-50) |
| M3x6 BHCS | V0.2, V2.4, Trident | `misumi.cb.cap-screw` (BCB3-6) |
| M3x6 FHCS | V2.4, Trident, Switchwire | `misumi.cb.cap-screw` (SFB3-6) |
| M5 1 mm shim | V2.4, Trident, Switchwire | `misumi.lbnr.nut-washer-shim` (`CIMRS5-10-1.0`; the BOM names no outer diameter) |
| M5x40 SHCS | V2.4, Switchwire, Legacy | `misumi.cb.cap-screw` (CB5-40) |
| MGN12H linear rail with one carriage | V2.4, Trident, Switchwire | `hiwin.mg.rail-set` (MGN12H1R…); `ldo.mgn.rail-set` (SLR12H, LDO-MGN12H) |
| Rubber foot | V0.2, Trident, Switchwire | not yet |
| GT2 20T toothed idler, 5 mm bore, 6 mm wide | V2.4, Trident | not yet: the MISUMI US page prints 2GT idlers with a 5 mm bore only for 30 teeth Second pass (SDP/SI): the metric GT2 pages and catalog PDFs on sdp-si.com are behind a bot challenge and cannot be fetched without a browser; the only reachable SDP/SI page is the inch catalog sheet, which prints 3/16 in bores up to 40 grooves, so no 5 mm bore row. |
| M3 hammer-head T-nut | V2.4, Trident | `misumi.hnt.nut` (HNTT5-3; slot 6, 2020) |
| M3 Washer | V2.4, Trident | `misumi.lbnr.nut-washer-shim` (`PWF3`) |
| M3x10 FHCS | V2.4, Trident | `misumi.cb.cap-screw` (SFB3-10) |
| M4 knurled nut (DIN 466-B) | V2.4, Trident | not yet: MISUMI's knurled nut FRNT4 (D 16, T 4) does not name DIN 466, and no maker's DIN 466 catalog table is in hand |
| M4x6 BHCS | V2.4, Trident | `misumi.cb.cap-screw` (BCB4-6) |
| M4x8 BHCS | Switchwire, Legacy | `misumi.cb.cap-screw` (BCB4-8) |
| M5 hex nut | V2.4, Legacy | `misumi.lbnr.nut-washer-shim` (`LBNR5`) |
| M5 T-nut for 2020 extrusion | Switchwire, Legacy | `misumi.hnt.nut` (HNTT5-5, pre-assembly) |
| MGN9H linear rail with one carriage | V2.4, Trident | `hiwin.mg.rail-set` (MGN9H1R…); `ldo.mgn.rail-set` (SLR9H, LDO-MGN9H) |
| MISUMI HBLCR5-B blind joint | V2.4, Trident | `misumi.hblcr.corner-bracket`: `HBLCR5-B` (the catalog's three-way corner bracket for HFS5 extrusion; no separate blind joint is named HBLCR5-B) |
| MISUMI HFSB5-2020 extrusion (cut to length, tapped) | V2.4, Trident | `misumi.hfs.extrusion`: HFSB5-2020 with TPW, LTP, RTP and the 2.4's Z extrusion `-LCP-RCP`; the Trident's `-AV<n>` (an added wrench hole) is not yet |
| OpenBuilds Cube Corner Connector | V2.4, Trident | not yet: no MISUMI US table; no other maker's page is used in this lane |
| Ø5 mm shaft (cut to length) | V2.4, Trident | `misumi.sfr.rotary-shaft` (`SFR5-60`; plain D5, 15 to 250 mm) |
| 2020 extrusion (vendor not named) | Switchwire | closest: `misumi.hfs.extrusion` (HFS5-2020-340); the BOM names no vendor |
| 3030 extrusion (vendor not named) | Switchwire | closest: `misumi.hfs.extrusion` (HFS6-3030-300/360/400); the BOM names no vendor |
| 3060 extrusion (vendor not named) | Switchwire | closest: `misumi.hfs.extrusion` (HFS6-3060-520); the BOM names no vendor |
| 3x6x0.5 Shim Washer | V0.2 | `misumi.lbnr.nut-washer-shim` (`CIMRS3-6-0.5`) |
| 625 Bearing | V2.4 | `misumi.brg.ball-bearing` (`B625ZZ`: 5 x 16 x 5) |
| 6x6x3mm Spacer (SS) | Switchwire | not yet |
| Die spring 8x4x20 mm | V0.2 | not yet |
| F623-RS Bearing | V0.2 | `misumi.brg.ball-bearing` (`FL623ZZ`: 3 x 10 x 4, flange 11.5 x 1; MISUMI prints metal shields, not the rubber seal of the RS) |
| GE5C Spherical Bearing | Trident | closest: `skf.ge.radial-bearing` (`GE5E`: 5 x 14 x 6, outer ring 4); SKF prints no GE 5 C, so this is the steel/steel size with the same outline, not the maintenance-free PTFE kind |
| GT2 16T pulley, 5 mm bore, 6 mm wide | V2.4 | not yet: the MISUMI US page prints only 3 and 4 mm bores for 16 teeth Second pass (SDP/SI): the metric GT2 pages and catalog PDFs on sdp-si.com are behind a bot challenge and cannot be fetched without a browser; the only reachable SDP/SI page is the inch catalog sheet, which prints 3/16 in bores up to 40 grooves, so no 5 mm bore row. |
| GT2 20T pulley, 5 mm bore, 9 mm wide | V2.4 | `misumi.gpa.timing-pulley` (GPA20GT2090-A-H5) |
| GT2 20T toothed idler, 5 mm bore, 9 mm wide | V2.4 | not yet: the MISUMI US page prints 2GT idlers with a 5 mm bore only for 30 teeth Second pass (SDP/SI): the metric GT2 pages and catalog PDFs on sdp-si.com are behind a bot challenge and cannot be fetched without a browser; the only reachable SDP/SI page is the inch catalog sheet, which prints 3/16 in bores up to 40 grooves, so no 5 mm bore row. |
| GT2 80T pulley, 5 mm bore, 6 mm wide | V2.4 | not yet: the MISUMI US page stops at 60 teeth Second pass (SDP/SI): the metric GT2 pages and catalog PDFs on sdp-si.com are behind a bot challenge and cannot be fetched without a browser; the only reachable SDP/SI page is the inch catalog sheet, which prints 3/16 in bores up to 40 grooves, so no 5 mm bore row. |
| GT2 closed belt loop, 6 mm wide, 188 mm | V2.4 | `misumi.gbn.belt-2gt` (`GBN188-2GT-60`) |
| GT2 open belt, 9 mm wide (cut to length) | V2.4 | not yet: no MISUMI US open-end 2GT page; the closed 9 mm belt is `misumi.gbn.belt-2gt` (`GBN188-2GT-90`); SDP/SI (second pass) lists GT2 open-end belts only on shop pages behind a browser challenge, and its readable belting table prints no thickness |
| LM8LUU Linear Bearing | Legacy | `misumi.lmu.linear-bushing` (`LMUW8`: 8 x 15 x 45, the double bushing; the single `LMU8` is the 24 mm LM8UU) |
| M2 Nut | V0.2 | `misumi.lbnr.nut-washer-shim` (`SLBNR2`; MISUMI lists M2 hex nuts in stainless steel only) |
| M2x6 FHCS | V0.2 | `misumi.cb.cap-screw` (PACK-SFB2-6) |
| M2x6 SHCS | V0.2 | not yet: not a length on the MISUMI US page of `misumi.cb.cap-screw` |
| M2x8 SHCS | V0.2 | `misumi.cb.cap-screw` (CB2-8) |
| M3 drop-in T-nut for 2020 extrusion | Trident | `misumi.hnt.nut` (HNTA5-3, post-assembly) |
| M3 Locknut | Trident | not yet: the 2019 US catalog pages read print no nylon insert nut table |
| M3 Post-install T-nut | V2.4 | `misumi.hnt.nut` (HNTA5-3; slot 6, 2020) |
| M3 T-nut for 2020 extrusion | Switchwire | `misumi.hnt.nut` (HNTT5-3, pre-assembly) |
| M3 T-nut for 3030 extrusion | Switchwire | `misumi.hnt.nut` (HNTT6-3; slot 8, 3030) |
| M3x10 BHCS | V0.2 | `misumi.cb.cap-screw` (BCB3-10) |
| M3x12 BHCS | V0.2 | `misumi.cb.cap-screw` (BCB3-12) |
| M3x12 FHCS (SS) | Switchwire | `misumi.cb.cap-screw` (SFB3-12) |
| M3x16 BHCS | V0.2 | not yet: not a length on the MISUMI US page of `misumi.cb.cap-screw` |
| M3x25 BHCS | V0.2 | `misumi.cb.cap-screw` (BCB3-25) |
| M3x30 BHCS | V0.2 | not yet: not a length on the MISUMI US page of `misumi.cb.cap-screw` |
| M3x35 BHCS | V0.2 | not yet: not a length on the MISUMI US page of `misumi.cb.cap-screw` |
| M3x40 BHCS | V0.2 | not yet: not a length on the MISUMI US page of `misumi.cb.cap-screw` |
| M3x8 BHCS | V0.2 | `misumi.cb.cap-screw` (BCB3-8) |
| M3x8 FHCS | V0.2 | `misumi.cb.cap-screw` (SFB3-8) |
| M5 drop-in T-nut for 2020 extrusion | Trident | `misumi.hnt.nut` (HNTA5-5, post-assembly) |
| M5 heat-set insert (M5x7x6) | Trident | not yet: no reachable maker table |
| M5 Post-install T-nut | V2.4 | `misumi.hnt.nut` (HNTA5-5; slot 6, 2020) |
| M5 T-nut for 3030 extrusion | Switchwire | `misumi.hnt.nut` (HNTT6-5; slot 8, 3030) |
| M5 Washer | Legacy | `misumi.lbnr.nut-washer-shim` (`PWF5`) |
| M5x40 BHCS | Trident | not yet: not a length on the MISUMI US page of `misumi.cb.cap-screw` |
| M8x16 BHCS | Switchwire | not yet: not a length on the MISUMI US page of `misumi.cb.cap-screw` |
| MakerBeam XL 15x15 extrusion | V0.2 | not yet |
| Makerbeam XL M3 t-nut | V0.2 | not yet: MakerBeam XL is not a MISUMI slot; no catalog page in this lane |
| MGN7H linear rail with one carriage (150 mm) | V0.2 | `hiwin.mg.rail-set` (MGN7H1R150); LDO SLR7H not yet (no LDO MGN7 drawing) |
| MR85 Bearing | V0.2 | `misumi.brg.ball-bearing` (`B675ZZ`: 5 x 8 x 2.5, MISUMI's name for the 675 size) |
| NEMA17 stepper with integrated TR8x4 lead screw | Trident | not yet: no maker drawing found that prints a TR8x4 (4 mm lead) motor |
| NEMA17 stepper with integrated TR8x8 lead screw | Legacy | not yet: the only maker drawing found (Changzhou Songyang SY42STH38, hosted by Pololu) labels its thread TR8x3, which Pololu says is wrong; the lead is not printed correctly by a maker |
| OpenBuilds Billet Angle Corner Connector (2020) | V2.4 | not yet: no MISUMI US table; no other maker's page is used in this lane |
| T8x8 anti-backlash flange nut | V0.2 | not yet: no maker page found that prints its dimensions (OpenBuilds lists it only as a STEP file; igus prints no anti-backlash nut at 8 mm trapezoidal: its JFRM pages list only a preloaded high-helix DS-thread nut, a different screw profile) |
| TR8x4 lead screw nut | Trident | not yet: the MISUMI US 2019 pages 834 to 841 and 850 print 8 mm nuts only at 1.5 mm pitch (slide screw sets at leads 1, 2, 12, 24), never 4 mm lead; igus (JFRM / DST-JFRM pages, checked 2026-12-18) lists 8 mm nuts only as TR8x1.5 (trapezoidal) and DS8x2/4/8/10/15/24/40 (dryspin high helix, a different screw profile that does not mesh a trapezoidal TR8 screw); no TR8x4 part number exists there |
| TR8x8 lead screw nut | Legacy | not yet: the MISUMI US 2019 pages 834 to 841 and 850 print 8 mm nuts only at 1.5 mm pitch (slide screw sets at leads 1, 2, 12, 24), never 8 mm lead; igus (JFRM / DST-JFRM pages, checked 2026-12-18) lists 8 mm nuts only as TR8x1.5 (trapezoidal) and DS8x2/4/8/10/15/24/40 (dryspin high helix, a different screw profile that does not mesh a trapezoidal TR8 screw); no TR8x8 part number exists there |
| Ø5x60 mm shaft, D cut | V2.4 | closest: `misumi.sfr.rotary-shaft` (`SFR5-60-FC1-G20`: MISUMI's set screw flat alteration, 0.5 mm deep, on one side; the catalog's own D-cut shaft starts at D6, and the BOM's flat length is not known) |

## Next families

Every "not yet" row, grouped into the families that would cover them, in the order they will be added. **Uses** counts the
rows of the family, once per build that lists them. Sizes are taken from the newest US catalog page of the vendor first.

| Order | Family | Rows | Uses | Builds |
|---|---|---|---|---|
| 1 | Socket head, button head and flat head cap screws, M2 to M8 | 32 | 72 | V0.2, V2.4, Trident, Switchwire, Legacy |
| 2 | Hex, lock and knurled nuts, washers and shims | 9 | 16 | V0.2, V2.4, Trident, Switchwire, Legacy |
| 3 | T-nuts for 20 and 30 mm slot extrusions (extends `misumi.hnt.nut`) | 10 | 12 | V0.2, V2.4, Trident, Switchwire, Legacy |
| 4 | GT2 timing pulleys and toothed idlers | 6 | 11 | V0.2, V2.4, Trident, Switchwire, Legacy |
| 5 | Ball bearings (F695, 625, MR85, F623), linear and spherical bearings (LM8LUU, GE5C) | 6 | 9 | V0.2, V2.4, Trident, Switchwire, Legacy |
| 6 | GT2 belts | 3 | 7 | V0.2, V2.4, Trident, Switchwire, Legacy |
| 7 | Heat-set inserts | 2 | 6 | V0.2, V2.4, Trident, Switchwire, Legacy |
| 8 | Lead screw nuts and lead screw motors | 5 | 5 | V0.2, Trident, Legacy |
| 9 | Extrusion joints and corner connectors (MISUMI HBLCR5-B, OpenBuilds) | 3 | 5 | V2.4, Trident |
| 10 | Shafts (5 mm, plain and D cut) | 2 | 3 | V2.4, Trident |

Left without a family for now, because no manufacturer catalog page gives their dimensions as one family: the M2x10
self-tapping screw, the 6x3 mm round magnet, the Bowden coupler, the rubber foot, the 6x6x3 mm spacer, the 8x4x20 mm die spring
and the MakerBeam XL 15x15 extrusion.
