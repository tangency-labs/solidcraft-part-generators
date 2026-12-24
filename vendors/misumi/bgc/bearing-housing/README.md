# MISUMI bearings with housings: thrust and short double bearing types

`misumi.bgc.bearing-housing` 0.1.1. Source: MISUMI FA catalog 2019 US, p.970 (thrust types) and p.971 (short double bearings,
retained); every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Types | Code | Example |
| --- | --- | --- |
| `BGCSB`, `BGCS`, `SBGCS` (standard), `BGCTB`, `BGCT` (pilot) | `<type><d>` | `BGCSB20` |
| `BGRE*` (round), `BGSE*` (square), `BGCE*` (compact) | `<type><bearing><seal>[-NA]` | `BGRE6000VV-NA` |

d is 7, 9, 12, 14, 17, 20, 25 or 30 mm (`SBGCS` up to 14). Each flange shape comes as `..B` (black oxide), without a letter (electroless
nickel) and with a leading `S` (stainless). The bearings are 606 to 6006 (the `S` types up to 6004), seals ZZ, VV and DD (VV not for 606).
NA ships the bearings and the retaining ring not assembled.
For d 17 to 30 the type column of the p.970 size table names only `BGCSB` among the standard types; its Available Types table
prints a dot for `BGCS` at those sizes too, so `BGCS17` to `BGCS30` are offered.

A code the page does not offer is refused with the reason, in the same words from SolidCraft and from the checker, with the code
that is offered when there is a near one.

## What is modeled

The shaft axis is X. x = 0 is the end face without counterbores (on pilot and spigot parts the end of the pilot); x = T is the
counterbore face, where the thrust part or the retaining ring sits. The distance A lies along Z, the flats W face -Y and +Y.

- **Printed and checked:** the housing bores and pockets with their depths, outline, pilot or spigot, mounting holes, counterbores and
  thread size; the set screw position B1 (thrust); the bearing sizes; the start of the retaining ring groove at 2 + (B x 2).
- **Approximate:** the inside of the bearings (plain bodies), the retaining ring and the size of its groove, the 4.2 mm bore of the M5
  set screw holes, the place of the loose parts with NA. The set screws are not modeled.
- **Not modeled:** tolerances, surface roughness, materials and the R0.3 or less at the foot of the pilot or spigot (left sharp).
