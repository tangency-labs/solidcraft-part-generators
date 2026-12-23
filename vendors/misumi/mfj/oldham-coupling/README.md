# MISUMI large bore Oldham couplings

`misumi.mfj.oldham-coupling` 0.1.0: set screw MFJ and keyed MFJWK, clamping MFJC, and the high rigidity MFJGWK, D 44 to 70, bores 14 to
38 mm. Source: MISUMI FA catalog 2019 US, pp.1110 and 1111. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<d1>-<d2>`, for example `MFJ44-15-20`; `LDC` or `RDC` before a bore taken in steps (`MFJ55-LDC19.5-RDC21`); `KLH<b>` or
`KRH<b>` for a wider keyway (`MFJWK55-22-26-KLH8`). d1 is the smaller bore.

| Type | D | Listed bores | LDC and RDC |
| --- | --- | --- | --- |
| `MFJ`, `MFJWK` | 44 | 14, 15, 16, 18, 20, 22 | 14 to 22 by 0.1 |
| `MFJ`, `MFJWK` | 55 | 18, 20, 22, 25, 26 | 18 to 26 by 0.1 |
| `MFJ`, `MFJWK` | 70 | 22, 25, 28, 30, 35, 38 | 22 to 38 by 0.1 |
| `MFJC` | 44 | 14, 15, 16, 18, 20 | 14 to 20 by 0.1 |
| `MFJC` | 55 | 18, 20, 22, 25 | 18 to 25 by 0.1 |
| `MFJC` | 70 | 22, 25, 28, 30, 35 | 22 to 35 by 0.1 |
| `MFJGWK` | 45 | 15, 16, 18, 20 | 15 to 20 by 1 |
| `MFJGWK` | 55 | 20, 22, 24, 25 | 20 to 25 by 1 |
| `MFJGWK` | 70 | 25, 28, 30, 35 | 25 to 35 by 1 |

KLH and KRH are printed for a 22 mm bore (b 8) and a 30 mm bore (b 10), on keyed types, without LDC or RDC. A code that is not offered is
refused with the reason; a code that lacks a hyphen is answered with the code it stands for. Not modeled, and refused: LK and RK, MFJCLK,
MFJCRK, MFJCWK, MFJCGWK and the spacer MFJS on its own.

## What is modeled

The coupling lies along the X axis, the d1 hub first, as three bodies: two hubs and the spacer.

- **Printed and checked:** D, L, l, F, the screw size M, d1, d2, d3, the keyway b and t, the MFJS spacer (D1, T, d3, W, G), A of the clamping type.
- **Scaled from the drawing, approximate:** the hub tongues; the clamp slit, screw clearance bore, head bore and head seat; the slots of
  the MFJGWK spacer. MFJGWK's spacer fills the space between the hubs.
- **Left out:** thread helix (screw holes are plain cylinders at M), the screws themselves, hub end chamfers.

The spacer's place is assumed: L - 2l is 2 mm more than T on MFJ, MFJWK and MFJC, taken as 1 mm on each side. The page draws the hubs
touching the spacer and prints no clearance.
