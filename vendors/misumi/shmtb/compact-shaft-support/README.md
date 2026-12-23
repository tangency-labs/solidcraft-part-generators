# MISUMI compact shaft supports

`misumi.shmtb.compact-shaft-support` 0.1.0: rectangular shaft supports that are screwed to a plate from above. Source: MISUMI FA catalog 2019 US,
pp.310-311; the thread pitch is from p.2409. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<H>`, for example `SHMPB8-10`: shaft diameter 8, height of the shaft axis 10 mm. Only the listed H are offered.

| Types | Shape | Materials | D | Codes |
| --- | --- | --- | --- | --- |
| `SHMTB`, `SHMTM`, `SHMTS` | set screw | carbon steel (black oxide, nickel plated), stainless steel | 6 to 40 | 99 |
| `SHMTBN`, `SHMTMN`, `SHMTSN` | wide set screw | the same | 8 to 40 | 102 |
| `SHMWB`, `SHMWM`, `SHMWS` | side slit | the same | 6 to 40 | 99 |
| `SHMPB`, `SHMPM`, `SHMPS` | split, two halves | the same | 6 to 40 | 117 |
| `SHMPBK`, `SHMPMK`, `SHMPSK` | split with two dowel holes | the same | 8 to 40 | 75 |
| `SHMPBN`, `SHMPMN`, `SHMPSN` | wide split | the same | 8 to 40 | 105 |

The H printed in parentheses are not offered with dowel holes. H, H1 and L1 differ between the set screw, side slit and split types for the same D.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

The shaft lies along X, the mounting face is z = 0, the back face x = 0. The front view of the page is seen from +X; its right side is +Y.

- **Printed and checked:** D, H, H1, L, T, L1, d, d1, l; the set screw thread M; the slit width C; the dowel holes Q x l1 at P.
- **Drawn, not dimensioned:** the slit centered on the bore axis, and to the right side in the side slit type.
- **Thread** is cosmetic on a bore of tap drill size, over the whole wall above the shaft bore. The tap drill size is not printed and never checked.
- **Approximate:** the place of the dowel holes along T, and their flat bottom.
- **Not modeled:** the set screws that come with the SHMT types, tolerances, surface roughness, material and surface treatment.
