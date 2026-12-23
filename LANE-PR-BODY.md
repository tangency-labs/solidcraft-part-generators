# misumi.geahb.spur-gear: MISUMI spur gears module 1.5 (2019 US p.1480 and p.1481)

GEAHB, GEAB, GEAKB and their BB, BG and S forms. One design, one row per number of teeth.

## Letters on the drawings: what the extension lines end at
In the model the gear axis is X. The tooth zone starts at x = 0 and the hub, where there is one, lies toward +X.

| Letter | Shapes | Extension lines end at | Side |
|---|---|---|---|
| B | K, A, B | the two ends of the toothed zone; in K and B the first end is the free end of the gear | toothed zone on the side away from the hub (drawn left) |
| L | K, B | the free end of the toothed zone and the free end of the hub | |
| l1 | K, B | the hub-side end of B and the free end of the hub | hub on one side only (drawn right) |
| l2 | K, B | the axis of the tapped hole and the free end of the hub (not the gear face) | measured from the hub end |
| M | K, B | leader to the thread of one radial hole | one hole, drawn on top, on the keyway side for keyway bores |
| D | K, A, B | tip circle | |
| d | K, A, B | chain line: reference circle | |
| G | K, A, B | root circle | |
| H | K, B | hub outside diameter; on K it equals D (the hub is the continuation of the pinion blank) | |
| P H7 | K, A, B | bore surface, through | |
| b, t (keyway page) | | b: the two flanks of the keyway; t: from the bore circle on the keyway center line to the keyway floor | keyway on top, same side as the tapped hole |

## Read from the pages
- Shapes: 12 and 13 teeth are A or K; 14 to 120 are A or B. A has no tapped hole. Without a shape letter: K for 12 and 13, B for 14 and up.
- Tapped hole only in GEAB forms and in GEAKB forms ordered with shape B.
- The keyway has a sharp floor corner (the keyway page prints R0.2 or less).
- Positioning of keyway and teeth is not fixed (printed note).

## Keyway source
p.1480 refers to "Keyway Dimension Details P.1469"; the US site does not serve that page. The table is taken from the MISUMI European
catalog's English Gears overview (p.1498), N keyways, b JS9 and t +0.1/0. It prints 10K = 4 x 1.8 as the p.1480 footnote does, which is the
cross-check between the two editions.

## Left out
- 17 tooth counts the dimension table lists but "Available Types" on p.1481 has no row for: 33, 39, 49, 51, 57, 63, 69, 76, 77, 78, 81, 88,
  91, 92, 96, 98, 99.
- GEAKB forms with shape K (12 and 13 teeth): the bore specification box says "Keyway + Tap (Shape B)", the shape list beside the table says
  "Shape B / Shape K".
- Bore 9N: the keyway table has no 9 mm row.
- Cutter run-out into the hub of shape K, all chamfers, tooth root fillet, backlash: not modeled.

## Tooth
Involute of module 1.5 and 20 degrees from the printed number of teeth, tooth thickness half the pitch on the reference circle (no
backlash). One three-point arc per flank, at most 0.02 mm from the involute; radial below the base circle. One tooth, patterned.
