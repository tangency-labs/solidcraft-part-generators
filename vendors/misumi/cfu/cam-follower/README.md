# MISUMI cam followers, standard, d 5 to 10

`misumi.cfu.cam-follower` 0.1.0: stud type cam followers with a crowned (CFUR, CFU) or flat (CFFR, CFR) outer ring. Source: MISUMI FA
catalog 2019 US, p.1070 (drawings, tables) and p.1071 (part number example, new part types for d 12 and above). Every data row in
`data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><d>-<D>`, for example `CFUR10-22`. Sizes d-D: 5-13, 6-16, 8-19, 10-22, 10-26.

| Types | Outer ring | Seal | Material |
| --- | --- | --- | --- |
| `CFUR`, `CFURS`, `CFURC` | crowned | with | bearing steel, stainless, stainless low dust |
| `CFU`, `CFUS` | crowned | without | bearing steel, stainless |
| `CFFR`, `CFFRS`, `CFFRC` | flat | with | bearing steel, stainless, stainless low dust |
| `CFR`, `CFRS` | flat | without | bearing steel, stainless |

That is 50 codes. With and without seal have the same shape here, because the inside of the roller is not modeled.

## What is modeled

One solid along the X axis, the head face at x = 0 and the thread end at x = L.

- **Printed and checked:** L, D, B1, B, d, the round r on both edges of the outer ring, the crown radius (R250 for d 5, R500 for d 6
  to 10), the grease hole diameter d1 in the head face only, the thread M and its length l from the stud end.
- **Scaled from the drawing (appearance, approximate):** the diameter of the side plates and the depth of the grease hole.
- **Not modeled:** rollers, seals, the gap between ring and side plates, chamfers, reliefs, the head slot and the hex nut.

The page draws one schematic for all sizes, so the drawing is not to scale for a given size. In its flat drawing the labels "With
Seal" and "No Seal" look exchanged against the crowned drawing; the shape here does not depend on it.
