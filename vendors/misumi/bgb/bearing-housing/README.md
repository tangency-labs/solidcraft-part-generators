# MISUMI bearings with housings: bottom mount and L-shaped

Version 0.1.2: a ball bearing in a machined steel, aluminum or stainless housing, from MISUMI's 2019 US catalog: bottom mount with one bearing
(p.1004), bottom mount with two bearings (p.1005) and L-shaped with one bearing (p.991). Every data row in `data/` cites its source in
`sources.toml`. No MISUMI CAD or images are included.

## Codes

`<type><bearing><seal>-<h>` for one bearing, `<type><bearing><seal>-<T>-<h>` for two, then `-KKC` or `-NA` when wanted. `h` is the height of
the shaft axis above the mounting face and `T` the housing thickness along the shaft, both in whole millimeters.

| Types | Shape | h | T |
| --- | --- | --- | --- |
| `BGBKB`, `BGBK`, `BGBKA`, `BGBKSA`, `BGBKS` | bottom mount, one bearing, retaining ring | listed values | fixed by the size |
| `BGBFB`, `BGBF`, `BGBFA`, `BGBFSA`, `BGBFS` | same | every 1 mm in the printed range | fixed by the size |
| `BGBWB`, `BGBW`, `BGBWA`, `BGBWSA`, `BGBWS` | bottom mount, two bearings, no retaining ring | listed values | two listed values |
| `BGBWFB`, `BGBWF` | same | every 1 mm in the printed range | two listed values |
| `BGBWTB`, `BGBWT`, `BGBWTA` | same | every 1 mm in the printed range | every 1 mm in Range(1) or Range(2) |
| `BGLKB`, `BGLK`, `BGLKA`, `BGLKSA`, `BGLKS` | L-shaped, one bearing, retaining ring | listed values | fixed by the size |
| `BGLFB`, `BGLF`, `BGLFA`, `BGLFSA`, `BGLFS` | same | every 1 mm in the printed range | fixed by the size |

The last letters name the housing: `B` black oxide steel, none nickel plated steel, `A` aluminum, `SA` aluminum with a stainless bearing, `S`
stainless with a stainless bearing. The bearing is one of 27 numbers, 623 to 6206 (bore 3 to 30 mm), where the page's Available Types table has a
dot. The seal is `ZZ`, `VV` or `DD`; `VV` is not made for 623, 624, 605 and 606, and bearings with `VV` or `DD` are always steel.

| Alteration | Meaning | Types |
| --- | --- | --- |
| `KKC` | 45 degree chamfer on both top corners: 5 mm for bores 3 to 8, 10 mm for 10 to 20, 12 mm for 25 and 30 | `BGBF`, `BGBWF`, `BGLF` types |
| `NA` | bearings and retaining ring delivered loose; drawn beside the housing | all |

Examples: `BGBK6000ZZ-30`, `BGBF6000ZZ-40-KKC`, `BGBW6000ZZ-25-30`, `BGBWT6206ZZ-100-80`, `BGLK6000DD-30`. The reader refuses any other code
with the reason and the page. `codes.txt` builds every type, every bearing in every shape, the ends of the ranges and both alterations.

## What is modeled

- The shaft axis lies along X, the mounting face at z = 0 and the center of L at y = 0. With one bearing, x = 0 is the face opposite the
  retaining ring and x = T the retaining ring face. With two bearings, x = 0 and x = T are the end faces.
- Bodies: `Housing`, then `Bearing` and `Retaining ring`, or `Bearing 1` and `Bearing 2`.
- Printed and checked: d, D, dh, B, h, H, L, L1 and T, the 2 mm shoulder, M with its M x 1.5 threaded depth, G, W, W1, S, d1 and the KKC chamfer.
- Appearance, approximate (never checked): each bearing is one plain ring; the retaining ring and its groove; the flat end of the tapped
  holes, which are plain holes at the nominal diameter; the place of loose parts (`data/appearance.csv`).
  No line view shows the opening of the retaining ring, only the product photos (2019 US p.1004 and p.991); its place at the top is approximate.
- Not modeled: tolerances, parallelism, concentricity, surface roughness, bearing accuracy class.

## Left out

- The alteration `KCC` (C2 chamfer): the page does not show which edges get it.
- `KKC` on the `BGBWT` types: the page prints it for the "h configurable" type and does not say whether "T and h configurable" is included.
- Two alterations on one code: the page prints them as alternatives.
- `T` between the two ranges of the `BGBWT` types (40 mm for 6000, for example): the page leaves it out of both ranges.
- MISUMI's other housings (T-shaped, flanged, low dust) and the Economy series `E-LBG...`. The US catalog prints all three
  families here, so no page of the Economy catalog is used. The Economy series is a separate product with its own codes.

The 2019 US catalog is the newest edition MISUMI serves as a text PDF.

0.1.1 adds the proof page (`tools/proof BGLF6000ZZ-30-KKC`) for the L-shaped types of p.991, with a dimension line for every letter of
that page's drawings. No part changed.

Not made, endorsed or checked by MISUMI.
