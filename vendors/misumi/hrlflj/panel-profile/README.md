# MISUMI panel slide rails, rail connectors, sheet holders and sliding door extrusions

`misumi.hrlflj.panel-profile` 0.1.0. Sources: MISUMI FA catalog 2019 US, p.2910-2911 and p.2981. Every data row in `data/` cites them.
Not made, endorsed or checked by MISUMI.

## Codes

| Code | Part | Length L, mm |
| --- | --- | --- |
| `HRLFLJ2-<L>`, `HRLFLJ3-<L>` | ABS slide rail for two or three 5 mm panels | 50 to 2000 in 1 |
| `HRLCN5-<L>`, `HRLCN6-<L>`, `HRLCN8-<L>` | connector between a slide rail and an extrusion | 50 to 2000 in 1 |
| `HRLCS5-<L>`, `HRLCS6-<L>`, `HRLCS8-<L>` | sheet holder | 50 to 2000 in 1 |
| `HRLSP` | slide spacer, 6 x 12 tube | 2000 only |
| `HRLFL-<L>` | aluminum slide rail for two panels | 50 to 3000 in 1 |
| `HFHRF5-2020-<L>`, `HFHRF6-3030-<L>`, `HFHRT6-3030-<L>` | sliding door extrusion for two, two and three panels | 50 to 4000 in 0.5 |

The three door extrusions take `-LTP`, `-RTP` or `-TPW`: tapped on the left, right or both ends (M5 depth 15, or M8 depth 24).
"Left" is the end at x = 0. The page is third angle, so seen from that left end the section looks as the catalog draws it: the right
of the drawing is -Y. The ribs of the door extrusions are toward +Y of their walls, the side slot of HRLFL toward -Y.

Refused, with the reason: `HRLSP-SET` (30 pieces), a length for HRLSP, a length outside the range or step, an alteration that is not
printed, and a door extrusion without its 2020 or 3030. `HRLPL` mounting plates, the door units `HRUA`/`HRUB` and the PVC sheets on the
same pages are other products and are not made here.

## What is modeled

One solid bar along X from x = 0 to x = L. The printed dimensions are exact; `data/outline.csv` holds every vertex. What the pages do
not print is scaled from the drawing (`data/scaled.csv`, shown by the check, never counted) and listed under "not guaranteed" in `generator.toml`. The printed masses and sectional areas are
not checked. The section areas come out close to the printed ones: HRLFL 265.3 (265), HFHRF5 307 (308), HFHRF6 522 (528),
HFHRT6 526 (529) mm2.
