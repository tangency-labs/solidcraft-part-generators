# MISUMI spur gears, module 0.8

GEAHB (straight bore) and GEAB (straight bore and tapped hole) spur gears with 20 degree pressure angle, from MISUMI's 2019 US catalog
p.1474 and p.1475. Every data row in `data/` cites its source in `sources.toml`. No MISUMI CAD or images are included. The module 1.5
gears of the same name are `misumi.geahb.spur-gear`.

## Codes

`<type>0.8-<teeth>-<B>-[<shape>-]<bore>`, for example `GEAB0.8-25-5-B-6` or `GEABS0.8-15-7-K-5`.

| Field | Values | Page |
| --- | --- | --- |
| type | GEAHB, GEAB in brass; with N 1045 carbon steel, B black oxide, G electroless nickel, S 304 stainless steel | p.1474 |
| teeth | 12-30, 32-36, 38-40, 42, 44-46, 48-52, 54-58, 60, 62-66, 68-70, 72, 75-78, 80, 81, 84, 85, 88, 90-92, 95, 96, 98-100, 120 | pp.1474, 1475 |
| B | 7 for 12 to 15 teeth, 5 or 7 for 16 to 32, 5 for 33 to 50, 7 from 51 | pp.1474, 1475 |
| shape | K (pinion with hub) for 12 to 15; A (no hub) or B (hub on one side) from 16; without it K for 12 to 15 and B for 16 to 50 | pp.1474, 1475 |
| bore | whole mm in the printed range, 6.35 for 13 to 50 teeth | pp.1474, 1475 |

## The model

The axis is X, the toothed zone runs from x = 0 to x = B and the hub lies toward +X. A tooth and the tapped hole are on +Y. The flank is
the involute without backlash, one arc per flank; below the base circle it is a radial line. One tooth is drawn and patterned.

Not modeled: chamfers, root fillet, undercut, backlash, the run-out of the teeth into the hub of shape K, the set screw and all alterations.

## Refused

- The tapped types (GEAB...) from 51 teeth on: p.1475 leaves l2, the place of the tapped hole, empty (and M up to 69 teeth). The refusal
  names the straight bore type.
- Brass (GEAHB, GEAB) where the page prints a dash instead of a brass strength. The refusal names the carbon steel type.
- Shape A with a tapped hole, a shape or face width the row does not print, bores outside the printed range, alterations.
- A code without a shape from 51 teeth on: the page prints a default for 12 to 50 teeth only.
