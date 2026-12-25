# MISUMI adjusting stopper screws

`misumi.anb.stopper-screw` 0.1.0: screws with a spherical tip that stop or position a moving part, each with its included nut. Source: MISUMI
FA catalog 2019 US, pp.1694 and 1695 (`2019_US_1694.pdf`, both pages in one file). Every data row in `data/` cites its page.
Not made, endorsed or checked by MISUMI.

## Codes

Every code is `<type><M>-<L>`. Fine and coarse thread are separate types.

| Part | Fine thread | Coarse thread | Sizes |
| --- | --- | --- | --- |
| Hexagon socket, printed lengths | `ANB`, `ANBH`, `ANBS`, `SANB` | `ANBN`, `ANBNH`, `ANBNS`, `SANBN` | M3 to M20 |
| The same, nickel plated | `ANBM` | `ANBNM` | M3 to M12 |
| Hexagon socket, 1 mm steps | `ANFB`, `ANFBH`, `ANFBS`, `SANFB` | `ANFBN`, `ANFBNH`, `ANFBNS`, `SANFBN` | M3 to M20 |
| Wrench flats | `ANS`, `SANS` | `ANSN`, `SANSN` | M3 to M20 |
| Hexagon socket and flats at the tip | `HANS`, `SHANS` | `HANB`, `SHANB` | M4 to M12 |
| Hexagon bolt | `ANH`, `SANH` (from M4) | `ANHN`, `SANHN`, `ANHNS` (to M12) | M3 to M20 |
| Knurled knob | `ANKSB`, `ANKSM`, `ANKSS` | `ANKB`, `ANKM`, `ANKS` | M3 to M12 |

A code that the pages do not offer is refused with the reason, in the same words from SolidCraft and from the checker, and with the near code
where there is one: `ANB8-42` names `ANFB8-42`, `ANH3-20` names `ANHN3`.

## What is modeled

The screw lies along X with the tool end at x = 0 and the spherical tip at the other end. The nut is a second body on the thread.

- **Hexagon socket:** L with the tip, socket B1 with depth l, sphere SR.
- **Wrench flats:** two flats A over l1 at the end without the tip.
- **Hexagon socket and flats at the tip:** the socket at one end; at the other a tip end of diameter D and length E, with two flats t.
- **Hexagon bolt:** head B x H with the socket B1 in it, turned by 30 degrees; L is without the head; the thread starts at (l1).
- **Knurled knob:** knob B1 x A with C1 on its outer face and the socket B2 in it; L is without the knob; the thread starts at l1.
- **Nut:** B x T. On the bolt types T differs between fine and coarse thread on most sizes, and the knob types have their own T.

## Approximate, and not checked

- Threads are cosmetic. The knurl, thread end chamfers, nut chamfers, head chamfer, the round under the head and the drill point of the sockets
  have no size on the page and are left out.
- The place of the nut along the thread is chosen.
- (l1) of the bolt types and (C) are printed as reference values.
