# MISUMI nut-fixing tabbed bracket for 6 series extrusions

`misumi.hblfsr6.tabbed-bracket` 0.1.0: the cast aluminum bracket `HBLFSR6` for the 6 series (30 mm) extrusions. Its long tabs sit in the
slot and hold the nuts under the screw slots. Source: MISUMI FA catalog 2019 US, pp.2736 and 2737. Every data row in `data/` cites its page.
Not made, endorsed or checked by MISUMI.

## Codes

| Code | Upright x foot x width | Screw openings | Tabs | Alterations |
| --- | --- | --- | --- | --- |
| `HBLFSR6` | 28 x 28 x 20 | one slot for M6 in each leg | a long tab and an end tab on both legs | C, SET, SST, SEU, SSU, SEP, SSP, SEC |

One alteration per code, for example `HBLFSR6-C`. C is an M5 thread through each side wall, 12 from both mounting faces. The other
alterations are screw and nut sets; they are stated in the part properties and are not in the solid.

`HBLFS6` and `HBLFSB6` are in `misumi.hblfs.bracket`.

## Not made

- `HBLFSNK6`, `HBLFSNE6`: the side views draw hollows about 2.5 mm deep behind both 4.5 mm legs, and no view prints or shows how wide they
  are. A solid leg would be the wrong part. The page draws the tabs of `HBLFSNK6` under the foot and those of `HBLFSNE6` behind the
  upright; on the 5 series page `HBLFSNK5` and `HBLFSNE5` are the other way round.
- `HBLFSH6`: the page prints no thickness for its upright and side walls, no size for the corner of its toe, and no view shows how wide its tabs are.
- `HABL6`: a set of a joint plate, a joint bracket and a screw. The hook that grips the slot, the thickness of the bracket's arms, the
  bends of the plate and how the parts sit in each other are not printed.

## Which leg is which

The foot lies on the first extrusion and points toward you, the upright stands behind it. Lengths run from the corner of the two mounting
faces. The bracket has no left or right hand.

## What is modeled

Printed and checked: both leg lengths, the width, the foot's thickness, the square end of the foot slot (11.7) and the
center of its round end (22.3), the width of the upright slot, the
width and height of the foot's long tab, and the place of the M5 threads.

Not printed, scaled from the figure and marked approximate: side walls, upright thickness, the free edge, the width of the foot slot, the
ends of the upright slot, the length of the long tabs, the upright's long tab, the end tabs and the shallow relief behind the upright.
The upright's long tab is 4.8 high, scaled from the side view; the 4 printed for the foot's tab is not used for it.
The figure's two views put the center of the upright slot's round end at 22.3 and at 23.0; the smaller is used.

Chosen: the side-to-side place of the foot's end tabs, and the 4.2 tap drill. Left out: the relief under the foot, whose width no view
shows, the narrow rib on the foot's long tab, casting draft and rounds.
