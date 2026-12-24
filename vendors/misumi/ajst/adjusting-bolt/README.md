# MISUMI adjusting bolts

`misumi.ajst.adjusting-bolt` 0.1.0: bolts that push and pull a block. The neck between the collar and the head sits in the slot of a holder,
and the thread moves the part. Source: MISUMI FA catalog 2019 US, pp.1710 and 1711. Every data row in `data/` cites it. Not made, endorsed or
checked by MISUMI.

## Codes

`<type><M>-<L>`, for example `AJST8-25`: thread M8, 25 mm from the collar to the tip. L goes in 5 mm steps inside the range printed for the size.

| Head | Coarse thread: black oxide, nickel plated, stainless | Fine thread, in the same order | Sizes M |
| --- | --- | --- | --- |
| hexagon | `AJST`, `AJSTM`, `AJSTS` | `AJSTF`, `AJSTMF`, `AJSTFS` | 3 to 16 |
| hexagon, short neck | `AJSTC`, `AJSTCM`, `AJSTCS` | `AJSTCF`, `AJSTCMF`, `AJSTCFS` | 4 to 8 |
| hexagon with hex socket | `AJSTR`, `AJSTMR`, `AJSTSR` | | 4 to 8 |
| knurled knob with hex socket | `AJKTN`, `AJKTNM`, `AJKTNS` | `AJKTNF`, `AJKTNMF` | 3 to 16 |
| thin knurled knob | `AJSTK`, `AJSTKM`, `AJSTKS` | | 3 to 8 |

That is 1,636 codes. Not every size is offered in every type: there is no fine thread in M3 and M16, no stainless `AJSTS` in M12 and M16, no
`AJSTFS` in M12, and no `AJKTNS` in M3 and M10 to M16. `codes.txt` builds every size row and every type.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker, and with the right code where
there is one.

## What is modeled

The bolt lies along the X axis. The face of the collar that L starts from is at x = 0, the tip at x = L, the neck and the head are on the -X side.

- **Printed and checked:** M, L, the collar D and B, the neck d and T, the hexagon E and C, the hex socket E1 or E2 and its depth, the knob F and A,
  the shoulder of 1 mm (AJKTN) or 5 mm (AJSTK) in front of the knob, and C1 on the tip and on the outer rim of the knob.
- **Drawn at the middle of the limits:** d - 0.15 and T + 0.15 mm, because the printed limits leave out the nominal values. D is nominal.
- **Read from the drawing; not a printed dimension:** the diameter of the shoulder in front of the knob. Both figures draw it with the same
  lines as the collar, so it is the collar diameter D. Never checked.
- **Thread:** cosmetic, from the collar to the chamfer of the tip. The run-out drawn before the collar has no size and is not modeled.
- **Left out, no printed size:** the chamfer of the hexagon toward the neck, the cone below the hex socket, and the knurl. The AJSTK table
  prints no pitch, only a coarse thread.

`E` (the outside hexagon) and `E1` (the socket) of the AJSTR types take different wrenches.
