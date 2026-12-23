# MISUMI threaded stopper blocks

`misumi.ajltt.stopper-block` 0.1.0: blocks that hold an adjusting screw, stopper bolt or shock absorber as an end stop.
Source: MISUMI FA catalog 2019 US, pp.1700 and 1701 (one spread). Every data row in `data/` cites it. Not made, endorsed or checked
by MISUMI.

## Codes

`<type><M>-<H>`, for example `AJLTT5-15`: thread M5, 15 mm from the mounting face to the thread axis. The two-hole type is
`<type><No>-<first hole>-<second hole>-H<H>`, for example `AJWM2-M8-MSA12-H30`: the left hole M8, the right one M12 fine. `M`/`MA` is a
coarse thread, `MS`/`MSA` a fine one, `D`/`DA` a plain through hole.

| Types | Shape | Threads | M |
| --- | --- | --- | --- |
| `AJLTT`, `AJLTTM`, `AJLTTS` | L-shaped, parallel mounting | coarse | 3 to 20 |
| `AJLSTT`, `AJLSTTM` | L-shaped, parallel mounting | fine | 3 to 20 |
| `AJLCTY`, `AJLCTYM` | L-shaped, perpendicular mounting | coarse | 3 to 20 |
| `AJTN`, `AJTNM`, `AJTNS` / `AJTS`, `AJTSM`, `AJTSS` | T-shaped | coarse / fine | 3 to 20 |
| `AJFN`, `AJFNM`, `AJFNS` / `AJFS`, `AJFSM`, `AJFSS` | side counterbored | coarse / fine | 3 to 20 |
| `AJWB`, `AJWM`, `AJWS` | two-hole, No. 1 to 3 | chosen per hole | 3 to 20 |

The ending gives the finish: none is black oxide, `M` is electroless nickel plating, `S` is 304 stainless steel (no treatment printed);
`AJWB`, `AJWM`, `AJWS` in the same order. `AJFNS` and `AJFSS` of M8 and up are wider: L 50 and 65 instead of 44 and 60.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and from the checker; a code that
lacks a hyphen is answered with the code it stands for. (14) is offered as `MS14` only.

## What is not made

- The Bottom Mounting Type (`AJLN`, `AJLNM`, `AJLNS`, `AJLS`, `AJLSS`): the page prints its table but no drawing of it, so its
  letters cannot be tied to features.
- Stainless steel with a fine thread for the parallel type, and stainless steel for the perpendicular type: not printed.

## What is modeled

The mounting face is z = 0, the front view of the page is seen from -Y.

- **Printed and checked:** every letter of the tables on the feature its lines end at, the chamfers, the counterbores, the thread
  designation, position and length, and the volume.
- **At the printed limit:** the inside corner of the L-shaped types is drawn R2 ("R2 or less").
- **Approximate:** the tap drill bores (threads are cosmetic), the sharp inner corners of the T-shaped type, and the missing drill
  point under the base threads of the two-hole type.
- **Not checked:** surface roughness, material and surface treatment.

None of these blocks has a left or right hand: each has a mirror plane across its thickness.
