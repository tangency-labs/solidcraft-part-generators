# MISUMI cover screws (`misumi.cbbt.cover-screw`)

You can now insert MISUMI's cover screws, the screws that stay in a cover because their shank is thinner than their thread. Type the
ordering code: `CBBT5-20`, `FCBBS5-10-25`, `FGUTM6-8-20`, `FGUTS6-8-20`, `FRNCS6-8-20`, `GUTBG5-3-16` or `GUTBT8-10-20`. That is 6,230 codes in M3,
M4, M5, M6 and M8. A code that the catalog does not offer is refused with the reason and, when there is one, the near code.

Source: MISUMI FA catalog 2019 US, p.2400 and p.2401, file `2019_US_2400_001.pdf`. This is a newer edition than `2019_US_2400.pdf`. The two
differ in one place: the thread length of `FRNCS` M3 and M4 starts at 4 mm in the newer one and at 5 mm in the older one. The newer one is used.

Not the same as `misumi.cb.cap-screw`: `CB` and `BCB` have no thinner shank, and `BCB` M3 to M5 have other head sizes.

## Letters and features

Directions: the side views show the head at the left and the tip at the right. In the model the seat is at x = 0, the tip at +x, the head at -x.

| Letter | Types | Its lines end at |
| --- | --- | --- |
| L | all but FRNCS | the seat (the head's face toward the shank) and the end face of the tip. The head is not in it |
| L | FRNCS | the collar's face toward the shank and the end face of the tip. Neither the collar nor the head is in it |
| l (script) | all | the start of the thread, where the thin shank ends, and the end face of the tip. The end chamfer is in it |
| M | all | leader to the outside of the threaded end |
| d 0/-0.3 | all | the outside of the thin shank between the head and the thread |
| A, A1, A2 | all | the largest outside diameter of the head. Button head: at the seat |
| E | CBBT, FGUTM, FGUTS, GUTBG, GUTBT | the head's top face and the seat |
| E2 | FCBBS | the same as E |
| E1 | FRNCS | the knurled disk's top face and its underside. The collar is not in it |
| 2 | FRNCS | the knurled disk's underside and the collar's face: the collar's height |
| d2 | FRNCS | the outside of the collar |
| B, B2 | all but FRNCS | two opposite flats of the hexagon |
| C (min.) | CBBT, FCBBS | the head's top face and the flat floor of the hexagon, where the cone starts |
| t (max.) | GUTBG | the head's top face and the **tip of the cone**, which lies beyond the seat, inside the shank |
| t (max.) | GUTBT | the head's top face and the **flat floor** of the hexagon, inside the head |
| r 0.3 | all but FRNCS | the inner corner between the seat and the shank |

One-sided features:

- Head, socket, collar and knurl: on the head side (-x). The socket opens at the head's top face, away from the tip.
- Thread and end chamfer: at the tip (+x). The thin shank is next to the head.
- Button head: flat top at -x, widest at the seat.
- FGUTM and FGUTS: the head's chamfer is on the top edge, away from the seat.
- FRNCS: the collar is between the knurled disk and the shank.

## Scaled from the drawing, not printed

| Feature | Value for M3, M4, M5, M6, M8 | Scaled against |
| --- | --- | --- |
| Hexagon depth of FGUTM and FGUTS | 1.7, 2.3, 2.9, 3.5, 4.7 mm | E |
| Flat floor of the GUTBG hexagon | 1.5, 1.8, 1.8, 1.8, 1.8 mm | E and t, the smaller result |
| Flat top of the button head | 2.4, 3.3, 4.2, 4.9, 6.9 mm | A, d, M and B, the smallest result of both drawings |

L and the thread length are chosen with the code, so they set no scale for the head and were not used.

## Left out

Thread helix, end chamfer, cone under the hexagon, knurl, the chamfer on the head of FGUTM and FGUTS: drawn without a size, or not needed for
fit. The page shows no washer or ring supplied with the screws.

## Checked

- The generator's own tests and the shared tests. They run the recipe's sketches by calculation, not in SolidCraft.
- `tools/row-check`: no differences. `tools/table-check`: the head sizes and the length ranges agree with the page's text.
- Tests show that a mirrored screw, a thread next to the head, swapped letters and a wrong size fail the check.

Not done yet: the models have not been built in SolidCraft, so there are no check records, no preview and no proof page.
