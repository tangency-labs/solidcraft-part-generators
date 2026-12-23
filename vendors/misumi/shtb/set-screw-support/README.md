# MISUMI T-shaped shaft supports with set screw

`misumi.shtb.set-screw-support` 0.1.0: an upright block on a flange that is screwed to a plate, holding a shaft with a set screw from above.
Standard type (SHTB, SHTM, SHTS, SHTA), with dowel hole (K) and wide type (SHTBN, SHTMN, SHTSN). Source: MISUMI FA catalog 2019 US, p.306; the
thread pitch is from p.2409. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<H>`, for example `SHTB8-25`: shaft diameter 8, height of the shaft axis 25 mm. The types ending in H take any H of the printed range
in 0.1 mm steps: `SHTMH15-25.6`.

| Types | Shape | Materials | D | Codes with a listed H |
| --- | --- | --- | --- | --- |
| `SHTB`, `SHTM`, `SHTS`, `SHTA` | standard | carbon steel (black oxide, nickel plated), stainless steel, aluminum (clear) | 3 to 50; no listed H for 50 | 308 |
| `SHTBH`, `SHTMH`, `SHTSH`, `SHTAH` | standard, H from a range | the same | 3 to 50 | range |
| `SHTBK`, `SHTMK`, `SHTSK` | with a dowel hole | carbon steel (black oxide, nickel plated), stainless steel | 8 to 40 | 165 |
| `SHTBN`, `SHTMN`, `SHTSN` | wide; two set screws and four holes from D 30 | the same | 8 to 50 | 234 |

The H printed in parentheses are not offered with a dowel hole.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker: a D or H that is not listed
(with the printed list, and the right code when there is one), an H outside the range, a type the page does not print (with the nearest one). A code
that lacks its hyphen is answered with the code it stands for.

The slit types on the facing page (SHSTB and the others, p.307) are made by `misumi.shf.shaft-holder`.

## What is modeled

The shaft lies along X, the mounting face is z = 0, the back face x = 0. The front view of the page is seen from +X; its right side is +Y.

- **Printed and checked:** D, H, H1, L, T, S, W, L1 and d; the set screw thread M from the top face into the bore; the dowel hole Q x l1 of the K
  types; two screws and four holes, T / 2 apart, in the wide type from D 30.
- **Thread** is cosmetic on a bore of tap drill size, over the whole wall above the shaft bore.
- **Approximate:** the place of the dowel hole along T (the page draws it in the front view only), and its flat bottom.
- **Not modeled:** the set screws that come with the part, tolerances, surface roughness, material and surface treatment.
