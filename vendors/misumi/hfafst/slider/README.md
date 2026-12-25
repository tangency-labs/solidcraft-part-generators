# MISUMI tapped sliders for aluminum extrusions

`misumi.hfafst.slider` 0.1.0: white polyacetal sliders that run along the slot of an extrusion, for sliding doors and stops. Source: MISUMI FA catalog 2019 US,
p.2909. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

| Part number | L x W | Hole pitch | Holes | Extrusion |
| --- | --- | --- | --- | --- |
| `HFAFSTA5`, `HFAFSTB5` | 35 x 18 | 20 | M3 | HFS5 |
| `HFAFSTA5L`, `HFAFSTB5L` | 70 x 18 | 55 | M3 | HFS5 |
| `HFAFSTA6`, `HFAFSTB6` | 40 x 24 | 24 | M4 | HFS6 |
| `HFAFSTA6L`, `HFAFSTB6L` | 80 x 24 | 66 | M4 | HFS6 |
| `HFAFSTA8`, `HFAFSTB8` | 50 x 30 | 30 | M5 | HFS8, HFS8-45 |
| `HFAFSTA8L`, `HFAFSTB8L` | 100 x 30 | 80 | M5 | HFS8, HFS8-45 |

`HFAFSTA` has a straight web that is guided in the slot, `HFAFSTB` also a T-shaped head that holds it there.

## How a slider lies

The back of the plate is z = 0 and the web points up. The length runs along X and the width along Y, both about 0.

## What is modeled

- **Printed and checked:** plate, web, head, chamfers of the plate, hole places; on `HFAFSTA` also the corners of the web.
- **Drawn only, approximate, never checked:** on `HFAFSTB` the corners of the web and the 45 degree slope of the head.
- **Simplified:** the tapped holes have the nominal size and no thread.
- **Not made:** `HFAFSZA`, `HFAFSZB` and `HFBFSZB`, the counterbored sliders: the step on their back has no printed width and length.
- **Not checked:** material and tolerances.
