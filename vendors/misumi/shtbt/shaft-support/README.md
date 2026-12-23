# MISUMI T-shaped cast shaft supports

`misumi.shtbt.shaft-support` 0.1.0: upright cast blocks on a flange that hold a shaft above a plate. Source: MISUMI FA catalog 2019 US, pp.304 and
305; the thread pitch is from p.2409. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`<type><No.>` for the set screw type, No. being D then H (`SHTBT3030`); `<type><D>` for the wide types (`SHTCTN20`, `SHTDMN25`).

| Types | Shape | Materials | Sizes | Codes |
| --- | --- | --- | --- | --- |
| `SHTBT`, `SHTBM`, `SHTBS`, `SHTBA` | one set screw in the top | carbon steel (black oxide, nickel plated), stainless steel, cast aluminum | D 8 to 30, 9 sizes | 36 |
| `SHTCTN`, `SHTCMN` | wide, slit on the right, one clamp screw | carbon steel (black oxide, nickel plated) | D 10 to 30, 6 sizes | 12 |
| `SHTDTN`, `SHTDMN` | wide, split in two blocks, two clamp screws | carbon steel (black oxide, nickel plated) | D 10 to 30, 6 sizes | 12 |

The narrow side slit (`SHTCT`, `SHTCM`, `SHTCS`, `SHTCA`) and split (`SHTDT`, `SHTDM`, `SHTDA`) types are **not made**: the page prints their screw
thread and E, but no clearance hole and no counterbore. Scaled from the drawing, the clearance hole would be too small for the screw of most sizes.

A code that is not offered is refused with the reason, in the same words from SolidCraft and from the checker, and with the right code where there is one.

`misumi.shf.shaft-holder` makes the SHST and SHWT holders with a flat foot and `misumi.shsp.bottom-mount-support` the SHSP and SHSW supports that are
screwed on from below. No code is read by two of them.

## What is modeled

The shaft lies along Y, the mounting face is z = 0, the flange is centered on x = 0 and the thickness on y = 0. The front view of the page is seen
from -Y; its right side is +X.

- **Printed and checked:** D, H, H1, L, L2, S, T, A, L1, T1, d, C, E, d1, d2 and l; the threads M; R1 on the top edges of the upright and of the flange;
  C1 on both ends of the bore. The set screw type has two base holes, the wide types two (D 10 to 16) or four (D 20 to 30).
- **Two bodies** for the split types, `Lower block` and `Upper block`.
- **Scaled from the drawing:** the thread depth and tap drill depth of the clamp screws.
- **Not modeled:** the cast lettering, the cast draft, the screws, tolerances, surface roughness, material and surface treatment.
