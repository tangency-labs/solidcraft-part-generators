# MISUMI round belt pulleys and idlers, double groove

`misumi.mbwac.round-belt-pulley` 0.1.0: pulleys with two round belt grooves and a set screw hub (`MBWAC`, `MBWS`), and the matching idlers
with their bearing (`MBXAC`, `MBXS`). Source: MISUMI FA catalog 2019 US, p.1330 and p.1331. Every data row in `data/` cites its page.
Not made, endorsed or checked by MISUMI.

## Codes

| Part | Code | Example | Material |
| --- | --- | --- | --- |
| Pulley | `<type><P.D.>-<R>-P<bore>` | `MBWS30-1.6-P5` | `MBWAC` 5052 aluminum alloy, clear anodize; `MBWS` 304 stainless steel |
| Idler | `<type><P.D.>-<R>` | `MBXS30-1.6` | `MBXAC` 5052 aluminum alloy, clear anodize; `MBXS` 304 stainless steel |

P.D. is the pitch diameter, not the outside. R is the groove radius:

| R | P.D. | Round belt | `-DC` outside |
| --- | --- | --- | --- |
| 1.1 | 15, 20, 30 | 2 mm | P.D. + 0.8 |
| 1.6 | 20, 30, 40, 45 | 3 mm | P.D. + 1.2 |
| 2.1 | 23, 28, 30, 40, 45, 48 | 4 mm | P.D. + 1.6 |
| 2.6 | 28, 40, 50 | 5 mm | P.D. + 1.8 |
| 3.1 | 28, 38, 48, 50, 60, 75, 100 | 6 mm | - |
| 4.1 | 50, 60, 100 | 8 mm | - |
| 5.1 | 60, 100, 140 | 10 mm | - |

The bore is a whole number of mm inside the range the page prints for the size, for example P5 to P12 for `MBWAC30-1.6`. `-DC` at the end
orders the outside cut to the diameter above (`MBWAC40-2.6-P8-DC`, `MBXAC40-2.6-DC`); without it the outside is P.D. + 2.

A code that is not offered is refused with the reason, in the same words from SolidCraft and from the checker, and with the right code when
there is a near one. The page's alteration examples print `MBWA40` and `MBXA40`, but no table lists these types: they are refused, and the
answer names `MBWAC` and `MBXAC`.

## What is modeled

Both parts lie along the X axis with the left end face of the catalog drawing at x = 0.

- **Pulley** (body `Main`): the grooved disk at x = 0, the hub toward +X, the bore through, and two tapped holes in the hub, one up (+Z)
  and one in the far wall, away from the viewer (+Y).
- **Idler** (bodies `Main` and `Bearing`): the bearing goes in from x = 0 up to a shoulder; the smaller opening dh is at the other end.
- **Printed and checked:** every size in the tables, the groove shape (R, 1.8 between the grooves, 1 beside them on the pulley, arc centers
  0.1 outside the pitch line), the DC diameter and the sides.
- **Drawn, not printed:** the idler's groove pair is centered in T. Never checked.
- **Approximate:** the bearing is a plain ring; the tap drills.
- **Left out:** the hub end chamfer, the retaining ring and its groove (no size on the page), and the set screws.

The single groove pulleys and idlers of the pages before are other products and are not part of this generator.
