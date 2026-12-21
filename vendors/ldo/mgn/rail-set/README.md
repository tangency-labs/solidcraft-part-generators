# LDO MGN miniature linear rails (SLR stainless and MGN)

Version 0.1.0: LDO Motors' 9 mm and 12 mm miniature rails with one carriage, as used in Voron printers.
SLR9H and SLR12H are LDO's stainless rails; LDO-MGN9H/C and LDO-MGN12H/C are the rails on LDO's drawings.
Every data row in `data/` cites its source in `sources.toml`. No LDO CAD or images are included.

## Codes

- `SLR9H-1R-450`, `SLR9H-1R-240Z0`, `LDO-SLR12H-1R-400Z1`, `LDO-SLR12H-300`: the `LDO-` prefix and the `1R-` are optional,
  as LDO's own kit lists write them both ways. `Z0` or `Z1` names the preload; it does not change the geometry.
- `LDO-MGN9H-1R-300`, `LDO-MGN12C-1R-150`: the drawing's own rails. The `LDO-` prefix is required, because `MGN9H1R300` is
  a HIWIN code (`hiwin.mg.rail-set`).
- Any length is an order length (the drawings print "Order Length XXX", tolerance 0/-2), up to 1200 mm for size 9 and
  2000 mm for size 12. Those limits belong to this generator: LDO prints no maximum.

## Where the dimensions come from

LDO prints no drawing of its stainless SLR rails. An SLR code is built from the LDO MGN drawing of the same size
("MGN LINEAR RAIL LDO-MGN9H/C" or "LDO-MGN12H/C", rev. A, 9/12/20), which LDO's distributor gives as the SLR datasheet.
Stainless steel and the Z0/Z1 preload come from the names in LDO's Voron kit bills of materials and are not drawn or modeled.
The drawings themselves say the rail is Gr15 bearing steel with a light-clearance preload.

LDO's carriage body lengths differ from HIWIN's MGN values (MGN9H 30.8 against 29.9, MGN12H 31.8 against 32.4), so these
rails are not built from HIWIN's table.

## What is modeled

- Rail: width, height, counterbored mounting holes and pitch, as printed. The end distance E is printed without a value:
  the holes are placed symmetrically with E at least a quarter pitch (appearance, approximate).
- Carriage: overall length L, body length L1, width, height and the four M3 holes at B x C, as printed.
  Its clearance above the mounting surface, the seal lips inside L, the lubrication ports and the end-region cross sections
  are appearance, approximate.
- Not modeled: ball grooves, chamfers, screws, recirculation, masses (not printed).

## Not covered

LDO's SLR7H (Voron 0.2) has no LDO drawing, so it is refused, as are MGN7 and MGN15, two or more carriages, and C carriages
on SLR rails.

## Drawing overlay

The proof section is the rail's end face at x = 0 over the rail end view of LDO's drawing. Both sheets draw the same end
view, so it is not to scale; each axis is calibrated from the printed width and height. The grooves and chamfers drawn
there have no printed dimension and are not modeled, so the overlay is diagnostic.
