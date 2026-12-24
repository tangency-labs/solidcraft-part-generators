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

Counted again on 2026-12-24: of 92 rows, 57 are covered, 9 have a close part and 26 are not yet covered.

- **Covered:** a generator makes the printed size. The row names the generator and an ordering code.
- **closest:** a real part that differs in one named point, or a row whose BOM text leaves the part open. It is not counted as covered.
- **not yet:** no generator makes it. Where a page prints the size, the row says so; the pages are listed under "Next families".

| BOM item | Builds using it | This library |
|---|---|---|
| GT2 20T pulley, 5 mm bore, 6 mm wide | V0.2, V2.4, Trident, Switchwire, Legacy | `misumi.gpa.timing-pulley` (`GPA20GT2060-A-H5`) |
| GT2 open belt, 6 mm wide (cut to length) | V0.2, V2.4, Trident, Switchwire, Legacy | not yet: Gates prints it on p.67 of its Industrial Power Transmission catalog (LL2MR06, 2 mm pitch, 6 mm wide); `misumi.tbo.timing-belt` makes MISUMI's open end belts, which have no 2GT type; the closed belt is `misumi.gbn.belt-2gt` (`GBN188-2GT-60`) |
| M2x10 self-tapping screw | V0.2, V2.4, Trident, Switchwire, Legacy | not yet: MISUMI US p.2428 starts at M3; TR Fastenings prints M2 x 10 pan head screws for plastic in several head sizes, and the BOM names no head |
| M3 heat-set insert (M3x5x4) | V0.2, V2.4, Trident, Switchwire, Legacy | not yet: no page found that prints this size; TR Fastenings' M3 insert is 4.4 mm across and 5.8 mm long |
| 6x3 mm round neodymium magnet | V0.2, V2.4, Trident, Switchwire | `misumi.hxn.round-magnet` (`HXN6-3`: D 6, L 3; neodymium, nickel plated) |
| F695 Bearing | V2.4, Trident, Switchwire, Legacy | `misumi.brg.ball-bearing` (`FL695ZZ`: 5 x 13 x 4, flange 15 x 1; MISUMI's name for the flanged 695) |
| M3x12 SHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (`CB3-12`) |
| M3x16 SHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (`CB3-16`) |
| M3x20 SHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (`CB3-20`) |
| M3x30 SHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (`CB3-30`) |
| M3x40 SHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (`CB3-40`) |
| M3x8 SHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (`CB3-8`) |
| M5x10 BHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (`BCB5-10`) |
| M5x16 BHCS | V2.4, Trident, Switchwire, Legacy | closest: `misumi.cb.cap-screw` (`BCB5-15`, 1 mm shorter); MISUMI US prints M5 x 16 only as a tamper-proof screw with a pin in the socket (IBNP5-16, p.2420); TR Fastenings prints it as a plain ISO 7380 screw |
| M5x30 BHCS | V2.4, Trident, Switchwire, Legacy | `misumi.cb.cap-screw` (`BCB5-30`) |
| Bowden coupler / fitting | V0.2, V2.4, Legacy | not yet: the BOM names no size |
| M3 hex nut | V0.2, V2.4, Switchwire | `misumi.lbnr.nut-washer-shim` (`LBNR3`) |
| M3x25 SHCS | V2.4, Trident, Switchwire | `misumi.cb.cap-screw` (`CB3-25`) |
| M3x50 SHCS | V2.4, Trident, Switchwire | `misumi.cb.cap-screw` (`CB3-50`) |
| M3x6 BHCS | V0.2, V2.4, Trident | `misumi.cb.cap-screw` (`BCB3-6`) |
| M3x6 FHCS | V2.4, Trident, Switchwire | `misumi.cb.cap-screw` (`SFB3-6`) |
| M5 1 mm shim | V2.4, Trident, Switchwire | `misumi.lbnr.nut-washer-shim` (`CIMRS5-10-1.0`; the BOM names no outer diameter) |
| M5x40 SHCS | V2.4, Switchwire, Legacy | `misumi.cb.cap-screw` (`CB5-40`) |
| MGN12H linear rail with one carriage | V2.4, Trident, Switchwire | `hiwin.mg.rail-set` (`MGN12H1R300Z0C`); `ldo.mgn.rail-set` (`SLR12H-1R-400Z1`) |
| Rubber foot | V0.2, Trident, Switchwire | not yet: the BOM names no size, so no code can be named; `misumi.azf.counterbored-bumper` makes urethane feet in many sizes |
| GT2 20T toothed idler, 5 mm bore, 6 mm wide | V2.4, Trident | not yet: MISUMI US p.1425 prints 2GT idlers with a 5 mm bore only with 30 teeth, `misumi.agtf.toothed-idler` (`AGTFW30-GT2060-5`); SDP/SI's metric GT2 pages cannot be read without a browser |
| M3 hammer-head T-nut | V2.4, Trident | `misumi.hnt.nut` (`HNTT5-3`; slot 6, 2020) |
| M3 Washer | V2.4, Trident | `misumi.lbnr.nut-washer-shim` (`PWF3`) |
| M3x10 FHCS | V2.4, Trident | `misumi.cb.cap-screw` (`SFB3-10`) |
| M4 knurled nut (DIN 466-B) | V2.4, Trident | `misumi.hok.knurled-knob` (`NKM4`: M4, D 16, d 8, A 3.5, H 9.5, the five sizes TR Fastenings prints for its DIN 466 M4 nut; MISUMI does not name the standard) |
| M4x6 BHCS | V2.4, Trident | `misumi.cb.cap-screw` (`BCB4-6`) |
| M4x8 BHCS | Switchwire, Legacy | `misumi.cb.cap-screw` (`BCB4-8`) |
| M5 hex nut | V2.4, Legacy | `misumi.lbnr.nut-washer-shim` (`LBNR5`) |
| M5 T-nut for 2020 extrusion | Switchwire, Legacy | `misumi.hnt.nut` (`HNTT5-5`, pre-assembly) |
| MGN9H linear rail with one carriage | V2.4, Trident | `hiwin.mg.rail-set` (`MGN9H1R300Z0C`); `ldo.mgn.rail-set` (`SLR9H-1R-240Z0`) |
| MISUMI HBLCR5-B blind joint | V2.4, Trident | `misumi.hblcr.corner-bracket` (`HBLCR5-B`: the catalog's three-way corner bracket for HFS5 extrusion; no separate blind joint is named HBLCR5-B) |
| MISUMI HFSB5-2020 extrusion (cut to length, tapped) | V2.4, Trident | `misumi.hfs.extrusion` (`HFSB5-2020-470-LCP-RCP`, the 2.4's Z extrusion; also plain and with the TPW, LTP and RTP taps); the Trident's added wrench hole (AV) is not yet |
| OpenBuilds Cube Corner Connector | V2.4, Trident | not yet: no MISUMI US table; no other maker's page is used in this lane |
| Ø5 mm shaft (cut to length) | V2.4, Trident | `misumi.sfr.rotary-shaft` (`SFR5-60`; plain D5, 15 to 250 mm) |
| 2020 extrusion (vendor not named) | Switchwire | closest: `misumi.hfs.extrusion` (`HFS5-2020-340`); the BOM names no vendor |
| 3030 extrusion (vendor not named) | Switchwire | closest: `misumi.hfs.extrusion` (`HFS6-3030-300`, `HFS6-3030-360`, `HFS6-3030-400`); the BOM names no vendor |
| 3060 extrusion (vendor not named) | Switchwire | closest: `misumi.hfs.extrusion` (`HFS6-3060-520`); the BOM names no vendor |
| 3x6x0.5 Shim Washer | V0.2 | `misumi.lbnr.nut-washer-shim` (`CIMRS3-6-0.5`) |
| 625 Bearing | V2.4 | `misumi.brg.ball-bearing` (`B625ZZ`: 5 x 16 x 5) |
| 6x6x3mm Spacer (SS) | Switchwire | `misumi.dclb.stepped-spacer` (`DWSSS-D6-V3-L6`: outer diameter 6, bore 3, length 6; 304 stainless steel; the page prints the bore 0.1 to 0.3 mm over V) |
| Die spring 8x4x20 mm | V0.2 | not yet: the MISUMI US 2019 spring pages read (p.2520 to p.2546, without p.2528 and p.2534) print round wire springs, no die spring of this size |
| F623-RS Bearing | V0.2 | `misumi.brg.ball-bearing` (`FL623ZZ`: 3 x 10 x 4, flange 11.5 x 1; MISUMI prints metal shields, not the rubber seal of the RS) |
| GE5C Spherical Bearing | Trident | closest: `skf.ge.radial-bearing` (`GE5E`: 5 x 14 x 6, outer ring 4); SKF prints no GE 5 C, so this is the steel/steel size with the same outline, not the maintenance-free PTFE kind |
| GT2 16T pulley, 5 mm bore, 6 mm wide | V2.4 | not yet: MISUMI US p.1340 prints only 3 and 4 mm bores for 16 teeth; Gates' 2 mm pitch sprockets (p.185 of its Industrial Power Transmission catalog) have inch bores only (3/16 in for 16 grooves); SDP/SI's metric GT2 pages cannot be read without a browser |
| GT2 20T pulley, 5 mm bore, 9 mm wide | V2.4 | `misumi.gpa.timing-pulley` (`GPA20GT2090-A-H5`) |
| GT2 20T toothed idler, 5 mm bore, 9 mm wide | V2.4 | not yet: MISUMI US p.1425 prints 2GT idlers with a 5 mm bore only with 30 teeth, `misumi.agtf.toothed-idler` (`AGTFW30-GT2090-5`); SDP/SI's metric GT2 pages cannot be read without a browser |
| GT2 80T pulley, 5 mm bore, 6 mm wide | V2.4 | not yet: MISUMI US p.1340 stops at 60 teeth; Gates' 2 mm pitch sprockets (p.185 of its Industrial Power Transmission catalog) have inch bores only (5/16 in or more for 80 grooves); SDP/SI's metric GT2 pages cannot be read without a browser |
| GT2 closed belt loop, 6 mm wide, 188 mm | V2.4 | `misumi.gbn.belt-2gt` (`GBN188-2GT-60`) |
| GT2 open belt, 9 mm wide (cut to length) | V2.4 | not yet: Gates prints it on p.67 of its Industrial Power Transmission catalog (LL2MR09, 2 mm pitch, 9 mm wide); MISUMI US has no open end 2GT belt; the closed belt is `misumi.gbn.belt-2gt` (`GBN188-2GT-90`) |
| LM8LUU Linear Bearing | Legacy | `misumi.lmu.linear-bushing` (`LMUW8`: 8 x 15 x 45, the double bushing; the single LMU8 is the 24 mm LM8UU) |
| M2 Nut | V0.2 | `misumi.lbnr.nut-washer-shim` (`SLBNR2`; MISUMI lists M2 hex nuts in stainless steel only) |
| M2x6 FHCS | V0.2 | `misumi.cb.cap-screw` (`PACK-SFB2-6`) |
| M2x6 SHCS | V0.2 | closest: `misumi.cbss.low-head-screw` (`CBSS2-6`: M2, 6 mm long, but a head 1.1 mm high instead of 2); MISUMI US prints the exact screw in two types the cap screw generator does not make, SCB2-6 (stainless, p.2379) and CBE2-6 (p.2380) |
| M2x8 SHCS | V0.2 | `misumi.cb.cap-screw` (`CB2-8`) |
| M3 drop-in T-nut for 2020 extrusion | Trident | `misumi.hnt.nut` (`HNTA5-3`, post-assembly) |
| M3 Locknut | Trident | not yet: MISUMI US has no nylon insert nut on p.2428 to p.2433, and its U-nuts (p.2433) start at M4; TR Fastenings prints a DIN 985 M3 nut (5.5 mm across flats, 4 mm high); the BOM names no standard |
| M3 Post-install T-nut | V2.4 | `misumi.hnt.nut` (`HNTA5-3`; slot 6, 2020) |
| M3 T-nut for 2020 extrusion | Switchwire | `misumi.hnt.nut` (`HNTT5-3`, pre-assembly) |
| M3 T-nut for 3030 extrusion | Switchwire | `misumi.hnt.nut` (`HNTT6-3`; slot 8, 3030) |
| M3x10 BHCS | V0.2 | `misumi.cb.cap-screw` (`BCB3-10`) |
| M3x12 BHCS | V0.2 | `misumi.cb.cap-screw` (`BCB3-12`) |
| M3x12 FHCS (SS) | Switchwire | `misumi.cb.cap-screw` (`SFB3-12`) |
| M3x16 BHCS | V0.2 | closest: `misumi.cb.cap-screw` (`BCB3-15`, 1 mm shorter); MISUMI US prints M3 x 16 only as a tamper-proof screw with a pin in the socket (IBNP3-16, p.2420); TR Fastenings prints it as a plain ISO 7380 screw |
| M3x25 BHCS | V0.2 | `misumi.cb.cap-screw` (`BCB3-25`) |
| M3x30 BHCS | V0.2 | not yet: MISUMI US p.2388 stops at 25 mm in M3; TR Fastenings prints M3 x 30 in its ISO 7380 table |
| M3x35 BHCS | V0.2 | not yet: MISUMI US p.2388 stops at 25 mm in M3; TR Fastenings' ISO 7380 table for grade 10.9 steel has 30 and 40 mm but not 35 |
| M3x40 BHCS | V0.2 | not yet: MISUMI US p.2388 stops at 25 mm in M3; TR Fastenings prints M3 x 40 in its ISO 7380 table |
| M3x8 BHCS | V0.2 | `misumi.cb.cap-screw` (`BCB3-8`) |
| M3x8 FHCS | V0.2 | `misumi.cb.cap-screw` (`SFB3-8`) |
| M5 drop-in T-nut for 2020 extrusion | Trident | `misumi.hnt.nut` (`HNTA5-5`, post-assembly) |
| M5 heat-set insert (M5x7x6) | Trident | not yet: no page found that prints this size; TR Fastenings' M5 insert is 6.9 mm across and 9.5 mm long |
| M5 Post-install T-nut | V2.4 | `misumi.hnt.nut` (`HNTA5-5`; slot 6, 2020) |
| M5 T-nut for 3030 extrusion | Switchwire | `misumi.hnt.nut` (`HNTT6-5`; slot 8, 3030) |
| M5 Washer | Legacy | `misumi.lbnr.nut-washer-shim` (`PWF5`) |
| M5x40 BHCS | Trident | not yet: MISUMI US p.2388 stops at 30 mm in M5; M5 x 40 is printed only as a tamper-proof screw (IBNP5-40, p.2420); TR Fastenings prints it as a plain ISO 7380 screw |
| M8x16 BHCS | Switchwire | closest: `misumi.cb.cap-screw` (`BCB8-15`, 1 mm shorter); MISUMI US prints M8 x 16 only as a tamper-proof screw with a pin in the socket (IBNP8-16, p.2420); TR Fastenings prints it as a plain ISO 7380 screw |
| MakerBeam XL 15x15 extrusion | V0.2 | not yet: MakerBeam XL is not a MISUMI slot; its own published pages have not been read |
| Makerbeam XL M3 t-nut | V0.2 | not yet: MakerBeam XL is not a MISUMI slot; no catalog page in this lane |
| MGN7H linear rail with one carriage (150 mm) | V0.2 | `hiwin.mg.rail-set` (`MGN7H1R150Z0C`); LDO SLR7H not yet (no LDO MGN7 drawing) |
| MR85 Bearing | V0.2 | `misumi.brg.ball-bearing` (`B675ZZ`: 5 x 8 x 2.5, MISUMI's name for the 675 size) |
| NEMA17 stepper with integrated TR8x4 lead screw | Trident | not yet: no maker drawing found that prints a TR8x4 (4 mm lead) motor |
| NEMA17 stepper with integrated TR8x8 lead screw | Legacy | not yet: the only maker drawing found (Changzhou Songyang SY42STH38, hosted by Pololu) labels its thread TR8x3, which Pololu says is wrong; the lead is not printed correctly by a maker |
| OpenBuilds Billet Angle Corner Connector (2020) | V2.4 | not yet: no MISUMI US table; no other maker's page is used in this lane |
| T8x8 anti-backlash flange nut | V0.2 | not yet: no maker page found that prints its dimensions (OpenBuilds lists it only as a STEP file; igus prints no anti-backlash nut at 8 mm trapezoidal: its JFRM pages list only a preloaded high-helix DS-thread nut, a different screw profile) |
| TR8x4 lead screw nut | Trident | not yet: the MISUMI US 2019 pages 834 to 841 and 850 print 8 mm nuts only at 1.5 mm pitch (slide screw sets at leads 1, 2, 12, 24), never 4 mm lead; igus (JFRM / DST-JFRM pages, checked 2026-12-18) lists 8 mm nuts only as TR8x1.5 (trapezoidal) and DS8x2/4/8/10/15/24/40 (dryspin high helix, a different screw profile that does not mesh a trapezoidal TR8 screw); no TR8x4 part number exists there |
| TR8x8 lead screw nut | Legacy | not yet: the MISUMI US 2019 pages 834 to 841 and 850 print 8 mm nuts only at 1.5 mm pitch (slide screw sets at leads 1, 2, 12, 24), never 8 mm lead; igus (JFRM / DST-JFRM pages, checked 2026-12-18) lists 8 mm nuts only as TR8x1.5 (trapezoidal) and DS8x2/4/8/10/15/24/40 (dryspin high helix, a different screw profile that does not mesh a trapezoidal TR8 screw); no TR8x8 part number exists there |
| Ø5x60 mm shaft, D cut | V2.4 | closest: `misumi.sfr.rotary-shaft` (`SFR5-60-FC1-G20`: MISUMI's set screw flat alteration, 0.5 mm deep, on one side; the catalog's own D-cut shaft starts at D6, and the BOM's flat length is not known) |

## Next families

What is still missing, grouped into families: every "not yet" row, and the four "closest" screws, whose exact length a page listed below prints. **Uses** counts the
rows of the family, once per build that lists them; the order is by uses.

| Order | Family | Rows | Uses | Builds |
|---|---|---|---|---|
| 1 | Button head screws in the missing lengths, and M2x6 socket head | 8 | 11 | V0.2, V2.4, Trident, Switchwire, Legacy |
| 2 | GT2 open end belts, 6 and 9 mm | 2 | 6 | V0.2, V2.4, Trident, Switchwire, Legacy |
| 3 | Heat-set inserts, M3 and M5 | 2 | 6 | V0.2, V2.4, Trident, Switchwire, Legacy |
| 4 | M2x10 self-tapping screw | 1 | 5 | V0.2, V2.4, Trident, Switchwire, Legacy |
| 5 | GT2 pulleys (16 and 80 teeth) and 20 tooth idlers, 5 mm bore | 4 | 5 | V2.4, Trident |
| 6 | Lead screw nuts and lead screw motors | 5 | 5 | V0.2, Trident, Legacy |
| 7 | OpenBuilds corner connectors | 2 | 3 | V2.4, Trident |
| 8 | Bowden coupler (no size in the BOM) | 1 | 3 | V0.2, V2.4, Legacy |
| 9 | Rubber foot (no size in the BOM) | 1 | 3 | V0.2, Trident, Switchwire |
| 10 | MakerBeam XL extrusion and its T-nut | 2 | 2 | V0.2 |
| 11 | M3 nylon insert lock nut | 1 | 1 | Trident |
| 12 | Die spring 8x4x20 mm | 1 | 1 | V0.2 |

### Pages that print a missing size

Read on 2026-12-24. TR Fastenings prints one page per size, with a dimensioned drawing.

| BOM item | Page |
|---|---|
| GT2 open belt, 6 mm and 9 mm wide | Gates, Industrial Power Transmission catalog, p.67: LL2MR06 and LL2MR09. The page prints pitch and width, not the belt thickness or the teeth. <https://www.gates.com/content/dam/documents-library/catalogs/power-transmission-catalog.pdf> |
| M5x16 BHCS | <https://www.trfastenings.com/Products/Catalogue/Screws-and-Bolts/Hexagon-Socket-Screws/Button-Head/TR00004872> |
| M3x16 BHCS | <https://www.trfastenings.com/Products/Catalogue/Screws-and-Bolts/Hexagon-Socket-Screws/Button-Head/TR00004804> |
| M3x30 BHCS | <https://www.trfastenings.com/Products/Catalogue/Screws-and-Bolts/Hexagon-Socket-Screws/Button-Head/TR00004813> |
| M3x40 BHCS | <https://www.trfastenings.com/Products/Catalogue/Screws-and-Bolts/Hexagon-Socket-Screws/Button-Head/TR00004814> |
| M5x40 BHCS | <https://www.trfastenings.com/Products/Catalogue/Screws-and-Bolts/Hexagon-Socket-Screws/Button-Head/TR00004889> |
| M8x16 BHCS | <https://www.trfastenings.com/Products/Catalogue/Screws-and-Bolts/Hexagon-Socket-Screws/Button-Head/TR00004958> |
| M2x6 SHCS | MISUMI FA catalog 2019 US, p.2379 (SCB2-6, stainless steel) and p.2380 (CBE2-6, trivalent chromate): head 3.8 x 2, hexagon 1.5. <https://us.misumi-ec.com/pdf/fa/2019/2019_US_2378.pdf>, <https://us.misumi-ec.com/pdf/fa/2019/2019_US_2380.pdf> |
| M2x10 self-tapping screw | Pan head, B-type thread, head 3 x 0.6, 3.5 x 0.6 or 3.5 x 1 mm: TR00036699, TR00036706, TR00036713 on <https://www.trfastenings.com/Products/Catalogue/Fasteners-for-Plastic/Screws-for-Plastic/JCIS-B-Type-M1-point-4-to-M2-point-6/Pan-Head> |
| M3 Locknut | <https://www.trfastenings.com/Products/Catalogue/Nuts/Nylon-Insert/Thin/TR00000492> |

The DIN 466 M4 nut that `NKM4` was compared with: <https://www.trfastenings.com/Products/Catalogue/Nuts/Knurled/With-Collar/TR00000116>. The heat-set inserts that do not match:
<https://www.trfastenings.com/Products/Catalogue/Fasteners-for-Plastic/Inserts-for-Plastic/Heat-Sert/Unheaded>.
