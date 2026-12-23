# MISUMI side mount shaft supports

`misumi.shqb.side-mount-support` 0.1.0: flat blocks that hold a shaft and are screwed by two through holes to the side of a structure. Standard (SHQ,
a set screw holds the shaft), with slit (SHY), side slit (SHU) and split (SHZ, two blocks). Source: MISUMI FA catalog 2019 US, pp.322 and 323; the
thread pitch is from p.2409. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<H>`, for example `SHQM16-25`: shaft diameter 16, height of the shaft axis 25 mm. `<type><D>-HC<height>` orders another height in 0.1 mm
steps, more than the lowest and less than the highest printed H: `SHZM16-HC35.6`.

| Types | Shape | Materials | D | Codes with a printed H |
| --- | --- | --- | --- | --- |
| `SHQB`, `SHQM` | standard | carbon steel (black oxide, nickel plated) | 8 to 40, 12 sizes | 70 |
| `SHYB`, `SHYM`, `SHYS`, `SHYA` | with slit | carbon steel (black oxide, nickel plated), stainless steel, aluminum | 8 to 40, 12 sizes | 156 |
| `SHUB`, `SHUM`, `SHUS`, `SHUA` | side slit | carbon steel (black oxide, nickel plated), stainless steel, aluminum | 8 to 40, 12 sizes | 128 |
| `SHZB`, `SHZM`, `SHZS`, `SHZA` | split | carbon steel (black oxide, nickel plated), stainless steel, aluminum | 8 to 40, 12 sizes | 128 |

The aluminum types are thinner from D 18 on: T 15 instead of 16 and 20 instead of 22 mm.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker: a D or H that is not listed
(with the printed list, and the HC code when the height is inside its range), an HC at or outside the ends of the range, a type the page does not
print (with the nearest one). A code that lacks its hyphen is answered with the code it stands for.

`misumi.shf.shaft-holder`, `misumi.shsp.bottom-mount-support` and `misumi.sth.flanged-shaft-support` make other shaft supports. No code is read by
two of them.

## What is modeled

The shaft lies along X, the bottom face is z = 0, the back face x = 0. The front view of the page is seen from +X; its right side is +Y.

- **Printed and checked:** D, H, H1, H2, L, T, L1 and d of the two mounting holes; the set screw thread M from the top face into the bore; the slit
  or gap C; E; the clearance hole d2 and the counterbore d1 x l; the clamp thread M with its printed depth.
- **Sides:** with slit, the counterbore opens at the right side face and the thread is left of the slit. Side slit: the slit and the screw are on the
  right. All features are centered in T, so the other hand of either part is the same part turned half a turn about the upright axis.
- **Split type:** two bodies, `Lower block` and `Upper block`. The clamp screws lie on the same center lines as the mounting holes, L1 apart.
- **Threads** are cosmetic on bores of tap drill size.
- **Approximate:** the tap drill runs 0.6 to 2.0 mm past the printed thread depth, scaled from the drawing, and ends flat.
- **HC:** H1 moves with the bore, HC plus the printed number.
- **Not modeled:** the screws that come with the part, tolerances, surface roughness, material and surface treatment.
