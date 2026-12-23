# MISUMI spur gears, module 1.5

GEAHB, GEAB and GEAKB spur gears with 20 degree pressure angle, from MISUMI's 2019 US catalog p.1480 and p.1481. Every data row in
`data/` cites its source in `sources.toml`. No MISUMI CAD or images are included.

## Codes

`<type>1.5-<teeth>-15-[<shape>-]<bore>`, for example `GEAB1.5-20-15-B-8` or `GEAKBG1.5-30-15-A-10N`.

| Field | Values | Page |
| --- | --- | --- |
| type | GEAHB (straight bore), GEAB (straight bore and tapped hole), GEAKB (keyway; with a tapped hole in shapes B and K); endings B none, BB black oxide, BG electroless nickel, S 304 stainless steel | p.1480 |
| teeth | 12-30, 32, 34-36, 38, 40, 42, 44-46, 48, 50, 52, 54-56, 58, 60, 62, 64-66, 68, 70, 72, 75, 80, 84, 85, 90, 95, 100, 120; no stainless steel at 15, 32, 80 | p.1481 |
| shape | A (no hub), B (hub on one side), K (pinion, hub of the tip diameter, 12 and 13 teeth); without it K for 12 and 13, else B | p.1480 |
| bore | straight: whole mm in the printed range, 6.35 where the range starts at 6; keyway: 8N to 47N in the printed range, 10K with a tapped hole | p.1480 |

## The model

The axis is X, the toothed zone runs from x = 0 to x = 15 and the hub lies toward +X. A tooth, the keyway and the tapped hole are on
+Y. The flank is the involute without backlash, one arc per flank, within 0.02 mm; below the base circle it is a radial line. One tooth
is drawn and patterned.

Not modeled: chamfers, root fillet, undercut, backlash and the run-out of the teeth into the hub of shape K.

## Refused

17 tooth counts that the p.1480 table lists and Available Types on p.1481 does not (33, 39, 49, 51, 57, 63, 69, 76, 77, 78, 81, 88, 91,
92, 96, 98, 99); bore 9N (no keyway size printed); any other face width.

Keyway and tapped hole are offered in shape K: the box on 2019 US p.1480 prints only Shape B, the list beside the table prints Shape B and Shape K, and the European catalog p.1505 prints both in both places.

The keyway table comes from the MISUMI European catalog, because the US keyway page (P.1469) is not served.
