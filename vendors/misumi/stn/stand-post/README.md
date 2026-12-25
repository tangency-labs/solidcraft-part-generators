# MISUMI posts for stands

`misumi.stn.stand-post` 0.1.0: round posts with a groove for a set screw, solid or hollow, for device stands, brackets and post clamps. Source: MISUMI FA
catalog 2019 US, p.2230. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<L>`, for example `STNUG12-250`: D 12, 250 mm long.

| Solid | Hollow | Material | Surface |
| --- | --- | --- | --- |
| `STN` | `STA` | 1045 carbon steel, induction hardened | none printed |
| `STNM` | `STAM` | 1045 carbon steel, induction hardened | electroless nickel |
| `MSTNM` | `MSTAM` | 1045 carbon steel | electroless nickel |
| `GSTNM` | `GSTAM` | 1045 carbon steel | black oxide |
| `STNUG` | `SMSTAM` | 304 stainless steel | none printed |

D is 6, 8, 10, 12, 15, 20, 25, 30, 35, 40 or 50 mm. D 6 is offered as `STNM`, `MSTNM` and `STNUG` only, D 8 in the solid types only. L is any whole millimeter
in the range of the D, from 30 to 150 mm (D 6) up to 100 to 600 mm (D 50).

- `-MN` leaves out the groove: `STN8-100-MN`.
- `-MTC<M>` taps the end away from the groove, M x 2 deep, solid types from D 8: `STNM20-300-MTC8`.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker.

## What is modeled

A post along the X axis, as the page draws it: the end next to the groove at x = 0.

- **Printed and checked:** D, L, the place l of the groove, its width h at the diameter D, (D1) and (d), and the size, depth and end of the thread. (D1) and
  (d) are printed as reference dimensions.
- **Drawn at nominal size:** D. The limits of the fit g6 lie 0.004 to 0.025 mm below it.
- **Measured from the drawing; not a printed dimension:** the 45 degree flanks of the groove.
- **Approximate:** the tap drill. The thread is cosmetic, and the bore ends flat at the thread depth.
- **Not checked:** hardness, surface roughness, material and surface treatment.

Not built in SolidCraft yet: there are no check records and no preview.
