# MISUMI side mounting brackets for stand posts

`misumi.cltbd.stand-bracket` 0.1.0: clamp brackets that hold a round post parallel to a wall or plate. Cast (CLT), cast with dowel holes (CLP), with
slotted holes (CLN), compact (CLC) and a block without a flange (CLH). Source: MISUMI FA catalog 2019 US, p.2250 (cast, dowel, slotted) and p.2251
(compact, block); the thread pitch is from p.2409. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>`, for example `CLTBD20`: type and post diameter. 84 codes are offered:

| Types | Shape | D | Codes |
| --- | --- | --- | --- |
| `CLTBD`, `CLTMD` | cast iron, four counterbored holes | 20, 25, 30, 35, 40, 50 | 12 |
| `CLPBD`, `CLPMD` | the same with two dowel holes | 20, 25, 30 | 6 |
| `CLNB`, `CLNM`, `CLNA`, `CLNS` | machined, four slotted holes | CLNB 20, 25, 30, 40; CLNM 20 to 50; CLNA 20, 25, 50; CLNS 20, 25 | 15 |
| `CLCB`, `CLCNM`, `CLCBM`, `CLCAM`, `CLCS` | compact, one clamp screw | 20, 25, 30, 35, 40, 50; CLCS 20, 25, 30 | 27 |
| `CLHB`, `CLHNM`, `CLHBM`, `CLHAM`, `CLHS` | block, threads in the mounting face | CLHB and CLHNM 10, 12, 15; the others 10, 12, 15, 20, 25, 30 | 24 |

The letters after the first three give material and finish, and they differ between the shapes: nickel plated is `CLNM` but `CLCNM` and `CLHNM`, clear
anodized aluminum is `CLNA` but `CLCAM` and `CLHAM`.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker: a D that is not listed, a D that
the table lists but not for this type (with the types that have it), a type the pages do not print (with the nearest one). `CLHB20` is refused: the page
gives it as its part number example, but its own note offers D 20 to 30 only in CLHBM, CLHAM and CLHS.

## What is modeled

The post lies along X, B is centered on it. The mounting face is z = 0, the free end with the slit is up. +Y is the arm with the thread MA; the screw
heads sit in the counterbores of the other arm.

- **Printed and checked:** A, B, L, T, D, h, H, E, W, F, G, K, J, P, d, d1, Z, MA, M, S1, S2, the 2 mm depths of the relief and of the counterbores J, and C1.
- **Threads** are cosmetic on bores of tap drill size.
- **Approximate, scaled from the drawing:** the width of the relief in the mounting face of the cast types, and the depth of the threads M of the block
  types. Neither has a number on the page; the smallest result of all printed lengths in that direction is used, rounded down to 0.1 mm.
- **Dowel holes** have no printed depth; they are modeled through the flange.
- **Compact types** have one clamp screw, in the middle of B, as drawn and as included; the figure's label says 2-MA.
- **Not modeled:** screws and dowel pins, the 2 degree draft and the radii of the castings, tolerances, surface roughness, material and surface treatment.
