# MISUMI bar clamps for posts

`misumi.klka.bar-clamp` 0.1.0: clamps on a round arm or bar that turn a round post into an adjustable stand. The arm types (KLKA, MKA, ALKA, SLKA)
have a closed cross bore, a slit and one or two clamp screw holes. The bar types (BCLB, BCLM, BCLA, BCLS) have a head with an open saddle.
Source: MISUMI FA catalog 2019 US, p.2274; the thread pitch is from p.2409. Every data row in `data/` cites its page. Not made, endorsed or checked
by MISUMI.

## Codes

`<type><D>-<P>` for the arm types, for example `MKA10-30`: post diameter 10, arm 30 mm long from the shoulder. `<type><D>-<L>` for the bar types,
for example `BCLB16-70`: saddle diameter 16, bar 70 mm long from the head.

| Type | Material | D | Codes |
| --- | --- | --- | --- |
| `KLKA` | carbon steel, black oxide | 8, 10, 12, 15, 20, 25, 30, 35 | 24 |
| `MKA` | carbon steel, electroless nickel plating | 8 to 35, the same | 24 |
| `ALKA` | aluminum alloy, black anodize | 8 to 35, the same | 24 |
| `SLKA` | 304 stainless steel | 8 to 30 | 21 |
| `BCLB` | carbon steel, black oxide | 6, 8, 10, 12, 13, 15, 16, 20 | 16 |
| `BCLM` | carbon steel, electroless nickel plating | 6 to 20, the same | 16 |
| `BCLA` | aluminum alloy, black anodize | 8, 10, 12, 13, 20 | 10 |
| `BCLS` | 304 stainless steel | 6 to 20, all | 16 |

That is 151 codes. P is one of three listed lengths and L one of two for each D.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker: a D, P or L that is not
listed (with the printed list), or a D that is not offered in the type (with the types that have it). A code that lacks its hyphen is answered with
the code it stands for.

## What is modeled

The clamp bore axis is the Y axis, the arm or bar lies along X toward +X, and +Z is up in the front view of the page.

- **Printed and checked, arm types:** D, P, D1, A, B, E, H, W, d, d1, Z and M; S and the second screw of D 30 and 35. The screw and the slit are on the
  side away from the arm.
- **Printed and checked, bar types:** D, L, D1, B, G, E, H, J, C on the four front edges, C1 at the free end, the 2 mm slit, d, d1, Z and M. The screw is
  on the bar side; the slit runs past the head and ends inside the bar.
- **Sides:** the counterbore opens at the top face, the thread runs from the slit through the bottom face. Both kinds are the same when mirrored front
  to back, so there is no left-hand or right-hand part.
- **Threads** are cosmetic on bores of tap drill size.
- **Approximate:** the groove around the arm at the shoulder is drawn without a number. It is scaled from the drawing: 0.6 to 2.5 mm wide and 0.3 to
  1.4 mm deep.
- **Nominal sizes:** D1 g6 is a few micrometers under the nominal size that is drawn; the printed limits of D and D1 are properties of the part.
- **Not modeled:** the clamp screws that come with the part, and the center hole that may remain at the free end from 50 mm on.

The page prints D 12 H7 as +0.015/0 for the bar types and +0.018/0 for the arm types. Each part carries the limits of its own table.
