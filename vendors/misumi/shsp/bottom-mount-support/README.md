# MISUMI bottom mount shaft supports

`misumi.shsp.bottom-mount-support` 0.1.0: blocks that hold a shaft above a plate and are screwed on from below. Split (SHSP, standard and wide),
where the top comes off, and side slit (SHSW), one block with a slit on one side. Source: MISUMI FA catalog 2019 US, p.320 (split) and p.321 (side
slit); the thread pitch is from p.2409. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<H>`, for example `SHSPB10-25`: shaft diameter 10, height of the shaft axis 25 mm. `<type><D>-HC<height>` orders another height in 0.1 mm
steps, more than the lowest and less than the highest printed H: `SHSPB25-HC31.5`.

| Types | Shape | Materials | D | Codes with a printed H |
| --- | --- | --- | --- | --- |
| `SHSPB`, `SHSPM`, `SHSPS`, `SHSPA`, `SHSPK` | split | carbon steel (black oxide, nickel plated), stainless steel, aluminum (clear, black) | 8 to 40, 12 sizes | 160 |
| `SHSPBN`, `SHSPMN`, `SHSPSN` | split, wide, four base threads | carbon steel (black oxide, nickel plated), stainless steel | 10 to 40, 9 sizes | 75 |
| `SHSWB`, `SHSWM`, `SHSWS`, `SHSWA` | side slit | carbon steel (black oxide, nickel plated), stainless steel, aluminum (clear) | 8 to 40, 12 sizes | 128 |

The aluminum types are thinner from D 18 on: T 15 instead of 16 and 20 instead of 22 mm. HC is not available for the wide type.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker: a D or H that is not listed
(with the printed list, and the HC code when the height is inside its range), an HC at or outside the ends of the range, a type the page does not
print (with the nearest one). A code that lacks its hyphen is answered with the code it stands for.

`misumi.shf.shaft-holder` makes the neighbors SHST and SHWT with a foot that is screwed on from above, `misumi.sth.flanged-shaft-support` the flanged
STHR and STHS types. No code is read by two of them.

## What is modeled

The shaft lies along X, the mounting face is z = 0, the back face x = 0. The front view of the page is seen from +X; its right side is +Y.

- **Printed and checked:** D, H, H1, L, T, C, L1, E and T1; the clearance holes d and the counterbores d1 x l from the top face; the threads M from the
  gap down and the base threads M1 from the mounting face up, each with its printed depth. The slit and the screw of the side slit type are on the right.
- **Two bodies** for the split types, `Lower block` and `Upper block`, with the gap C between them.
- **Threads** are cosmetic on bores of tap drill size.
- **Approximate:** each bore ends flat 0.2 x M below the printed thread depth. The page draws the drill running on below the thread and gives no number for it.
- **HC:** H1 moves with the bore, HC plus the printed number.
- **Not modeled:** the clamp screws that come with the part, tolerances, surface roughness, material and surface treatment.
