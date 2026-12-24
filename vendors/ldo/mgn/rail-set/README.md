# LDO MGN miniature linear rails (SLR stainless and MGN)

Version 0.2.4: LDO Motors' 9 mm and 12 mm miniature rails with one carriage, as used in Voron printers.
SLR9H, SLR9C, SLR12H and SLR12C are LDO's stainless rails; LDO-MGN9H/C and LDO-MGN12H/C are the rails on LDO's drawings.
Every data row in `data/` cites its source in `sources.toml`. No LDO CAD or images are included.

## Codes

- `SLR9H-1R-450`, `SLR9H-1R-240Z0`, `LDO-SLR12H-1R-400Z1`, `LDO-SLR12H-300`: the `LDO-` prefix and the `1R-` are optional,
  as LDO's own kit lists write them both ways. `Z0` or `Z1` names the preload; it does not change the geometry.
- `SLR9C-1R-227Z1`, `SLR12C-1R-235Z1`: the stainless rails with the short C carriage, as LDO's Positron V3.2 bill of materials
  names them.
- `LDO-MGN9H-1R-300`, `LDO-MGN12C-1R-150`: the drawing's own rails. The `LDO-` prefix is required, because `MGN9H1R300` is
  a HIWIN code (`hiwin.mg.rail-set`).
- Any length is an order length (the drawings print "Order Length XXX", tolerance 0/-2), up to 1200 mm for size 9 and
  2000 mm for size 12. Those limits belong to this generator: LDO prints no maximum.
- Lengths are whole millimeters without a leading zero (`SLR9H-1R-0450` is refused).

## Where the dimensions come from

LDO prints no drawing of its stainless SLR rails. An SLR code is built from the LDO MGN drawing of the same size
("MGN LINEAR RAIL LDO-MGN9H/C" or "LDO-MGN12H/C", rev. A, 9/12/20), which LDO's distributor gives as the SLR datasheet.
Stainless steel and the Z0/Z1 preload come from the names in LDO's Voron and Positron kit bills of materials and are not drawn or modeled.
The drawings themselves say the rail is Gr15 bearing steel with a light-clearance preload.

LDO's carriage body lengths differ from HIWIN's MGN values (MGN9H 30.8 against 29.9, MGN12H 31.8 against 32.4), so these
rails are not built from HIWIN's table.

## What is modeled

- Rail: width, height, counterbored mounting holes and pitch, as printed. The end distance E is printed without a value:
  the holes are placed symmetrically with E at least a quarter pitch (appearance, approximate).
- Carriage: overall length L, body length L1, width, height and the four M3 holes at B x C, as printed.
  Its clearance above the mounting surface, the seal lips inside L and the end-region cross sections
  are appearance, approximate.
- Not modeled: ball grooves, chamfers, screws, recirculation, masses (not printed).

LDO's sheets show no lubrication port, and new parts have none.
Drawn on LDO's sheets without a size and not modeled: the shallow recess along the middle of the carriage top, the small groove in one side wall of the carriage, the small notch in the rail base and the laser engraving on the carriage.

## Shape revisions

- 1: as first released, with a bore in each carriage end face (1.4 mm on size 9, 2 mm on size 12, 1 mm deep). It was an addition
  of the model. A part saved before revision 2 keeps it.
- 2 (0.2.4): no bore in the carriage end faces. Insert the code again for this shape.

## Not covered

Refused as not modeled: SLR7H (Voron 0.2), SLR15C, MGN7 and MGN15, whose dimensions are not on the two cited drawings, and the
wide SLRW rails. Two or more carriages are refused: LDO lists its size 9 and 12 rails with one.

## Unclear, left as is

- Preload: the bills of materials print `SLR9H` with `Z0` only, `SLR9C` and `SLR12C` with `Z1` only, and `SLR12H` with both. Every
  SLR rail accepts `Z0`, `Z1` or no preload.
- Length: the drawings print "Order Length XXX" (rail views) with no shortest, longest or step. Any whole length that holds the
  carriage is accepted, up to this generator's limits. The tolerance 0/-2 can make a rail of the shortest accepted length
  slightly shorter than its carriage.

## Drawing overlay

The proof section is the rail's end face at x = 0 over the rail end view of LDO's drawing. Both sheets draw the same end
view, so it is not to scale; each axis is calibrated from the printed width and height. The grooves and chamfers drawn
there have no printed dimension and are not modeled, so the overlay is diagnostic.
