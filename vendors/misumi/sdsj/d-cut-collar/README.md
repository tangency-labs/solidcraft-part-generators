# MISUMI D cut compact shaft collars

`misumi.sdsj.d-cut-collar` 0.1.0: narrow clamp collars with a flat on the outside (the D cut) that carries two tapped holes. Source: MISUMI
FA catalog 2019 US, p.360 (drawings, size table, notes). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<B>`, for example `SDSJ16-8`: slit collar, shaft 16, width 8. B follows D. 42 codes.

| Types | Form | Material and surface |
| --- | --- | --- |
| `SDSJ`, `SDNJ` | slit, split | 1045 carbon steel, black oxide |
| `PSDSJ`, `PSDNJ` | slit, split | 1045 carbon steel, electroless nickel plating |
| `SSCDSJ`, `SSCDNJ` | slit, split | 304 stainless steel |

D is 10, 12, 15, 16, 20, 25 or 30; B is 8 up to D 20, 10 for D 25 and 12 for D 30. A code that is not in the catalog is refused with the
reason, in the same words from SolidCraft and from the checker; a code without B, or without a hyphen, is answered with the real code.

## What is modeled

The collar axis is Z, its faces at z = 0 and z = B. As the front view is printed, +X is right and +Y is up.

- **Printed and checked:** D1, B, the flat at H above the axis, the bore (D + 0.03), the slit W, its blind end Z on the right of the slit
  types, the clamp screw on the left (both sides on split types) with its thread M above the slit, clearance d and head seat R at Y below,
  the two M1 holes in the flat P apart, threaded h deep, and the chamfers C on both faces.
- **Lower bound:** Z of D 10 and D 12 is printed as a range.
- **Approximate:** the tap drills under the cosmetic threads.
- **Left out:** the clamp screws.
- **Not checked:** tolerances, surface roughness, material and surface treatment.

The bore is round: "D cut" names the outside flat. The catalog notes that the halves of a split collar must keep the orientation they
were shipped in.
