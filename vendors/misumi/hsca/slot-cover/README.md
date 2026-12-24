# MISUMI slot covers for aluminum extrusions

`misumi.hsca.slot-cover` 0.1.0: the strips that close the slots of the 5, 6, 8 and 8-45 series extrusions, in aluminum, resin, elastomer,
soft PVC and sponge. Source: MISUMI FA catalog 2019 US, pp.2902 to 2904. Every data row in `data/` cites its page. Not made, endorsed or
checked by MISUMI.

## Codes

The size is the extrusion series. The color letter is part of the code: B black, S light gray, Y yellow, R red (vermilion for HSCJ).

| Code | Cover | Sizes | Colors | Length |
| --- | --- | --- | --- | --- |
| `HSCZ6-100` | aluminum, low profile | 6, 8, 845 | none | 50 to 2500 mm, 1 mm steps |
| `HSCM5-100` | aluminum | 5, 6, 8 | none | 50 to 4000 mm, 1 mm steps |
| `HSCA5-B`, `HSCA5-B-SET100` | resin (polyethylene) | 5, 6 | B, S, Y, R | 2 m |
| `HSCAS5-S-SET5` | the same section, set of 5 | 5, 6 | B, S | 1.5 m |
| `HSCL5-B`, `HSCL5-B-SET100` | soft resin | 5, 6 | B, S | 2 m |
| `HSCLS5-S-SET5` | the same section, set of 5 | 5, 6 | B, S | 1.5 m |
| `HSCB8-S` | elastomer | 5, 6, 8 | S | 2.7 m |
| `HSCV6-B` | soft PVC | 5, 6 | B, S | 5 m |
| `HSCJ6-B-12` | sponge | 5, 6, 8 | B, R | 12 m (the 12 in the code) |
| `HSCJF5-R-500` | sponge, cut to length | 5, 6, 8 | B, R | 100 to 3000 mm, 1 mm steps |

Size 8 of HSCM, HSCB and HSCJ is printed for the 8 and the 8-45 series. A set is drawn as one piece.

A code the page does not print is refused with the reason, in the same words from SolidCraft and from the checker, and with the right code
where there is a near one: `HSCA5-B-SET5` names `HSCAS5-B-SET5`, `HSCJ6-B-500` names `HSCJF6-B-500`, `HSCA5B` names `HSCA5-B`.

## Printed, but not modeled

- **HSCZ5**: 4.1 is printed for the width that goes into the slot, and the same drawing shows it 6 mm wide. A fit size is not guessed.
- **HSCA8, HSCL8, HSCAS8, HSCLS8, HSCA845, HSCL845**: the printed heights 0.7 and 12.4 (12.9) of the drawing do not share one scale. The heights
  of the clip ribs have no number and would come out more than 1 mm apart.
- **HSCV8**: the printed heights 1 and 8 do not share one scale; the height of the foot has no number.
- **HSCG, HSCK, HSCD, HSCWF** (seal, non-slip and protection covers, p.2905) and **HSDP** (panel clamps, p.2902), with their F types: the page
  prints outer sizes, but not the curves, walls and inner openings these sections consist of.

## What is modeled

The cover lies along the Z axis, one end at z = 0. The outside face is at y = 0, the slot side points to -y, x = 0 is the center.

- **Printed and checked:** every number on the drawing of the size, measured where its extension lines end, on the left and on the right side
  on its own; the length; the outside face up and the channel open to the slot side only.
- **Scaled from the drawing, never checked:** the sizes without a number (`data/scaled.csv`). Each is taken from the drawing of its own size,
  against every printed length in the same direction (`data/drawn.csv`), smallest result, rounded down to 0.1 mm. The channel
  of HSCV6 is a half circle on the bottom face, so its depth follows from its scaled width; no HSCV channel closes a round bore.
- **Clip tips of HSCZ:** the extension lines of 6.2, 7.9 and 8 end at the outer sides of the tips, so they are drawn there; the
  drawing shows the tips 1.5 to 2 mm further apart.
- **Left out:** small roundings, the notch in the channel of HSCM, the slight lean of the clip legs of HSCZ and HSCA5, the undercuts below the lips
  of HSCV. The shape a cover takes when it is pressed into a slot is not drawn either.

## Other generators

The extrusions are made by `misumi.hfs.extrusion`, their end caps by `misumi.hfc.end-cap`.
