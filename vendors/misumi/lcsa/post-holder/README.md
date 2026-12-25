# MISUMI post holders for aluminum extrusions

`misumi.lcsa.post-holder` 0.1.0: aluminum blocks that hold a round post on an extrusion. Two screws hold the base, a key sits in the slot, and a clamping
screw closes the slit on the post. Source: MISUMI FA catalog 2019 US, p.2914. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

| Part number | Post | Extrusion | Post diameter D |
| --- | --- | --- | --- |
| `LCSA5-D` | across the extrusion | HFS5 | 6, 8, 10 |
| `LCSA6-D` | across the extrusion | HFS6 | 8, 10, 12 |
| `LCSBN5-D` | along the extrusion | HFS5 | 6, 8, 10 |
| `LCSBN6-D` | along the extrusion | HFS6 | 8, 10, 12 |

For example `LCSA6-10`. `LCSB` is the older name of `LCSBN`; MISUMI changed it when the mounting holes got counterbores.

## How a holder lies

The mounting face is z = 0, the key points down and the block up. The long side of the base runs along X, as the extrusion does. The head of the clamping
screw lies on the +X side of `LCSA` and on the +Y side of `LCSBN`.

## What is modeled

- **Printed and checked:** base, key, block, post bore, slit, clamping screw holes, mounting holes, counterbores, the rounds of the block and the key.
- **Left out:** the 1 mm round along the front edge of the base, the thread helix, the screws.
- **Worth knowing:** on `LCSA` the printed Ra is 1 mm smaller than half the base width, so each end keeps a flat of 2 mm where the page draws a half circle.
- **Not checked:** material, surface treatment and tolerances. The page prints no mass.
- **Not made:** the square post holders `LCAH` and `LCAC` of the same page.
