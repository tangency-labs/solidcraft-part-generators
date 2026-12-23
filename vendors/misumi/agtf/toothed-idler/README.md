# MISUMI toothed idlers with bearings

`misumi.agtf.toothed-idler` 0.1.0: flanged, toothed idlers for 2GT, 3GT and 5GT timing belts with their ball bearings (AGTF, BGTF, AGTFW,
BGTFW). Source: MISUMI FA catalog 2019 US, pp.1424-1425. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><teeth><belt>` with a center bearing, `<type><teeth>-<belt>-<d>` with a bearing on both sides: `AGTF40GT2060`, `AGTFW30-GT2060-5`.

| Types | Bearing | Material | 2GT | 3GT | 5GT |
| --- | --- | --- | --- | --- | --- |
| `AGTF` | center | aluminum, clear anodize | 40T (d 6), belts 6 and 9 mm | 30T | 20, 24, 28, 30T |
| `BGTF` | center | carbon steel, black oxide | none | none | 20, 24, 28, 30T |
| `AGTFW` | both sides | aluminum, clear anodize | 30T (d 5), belts 4, 6 and 9 mm | 20, 24, 30T | 20, 30, 32, 36T |
| `BGTFW` | both sides | carbon steel, black oxide | none | none | 20, 30, 32, 36T |

That is 45 codes, all of them in `codes.txt`.

**For printers with 2GT belts:** the only 5 mm shaft size in 2GT has 30 teeth (`AGTFW30-GT2040-5`, `-GT2060-5`, `-GT2090-5`). The catalog
page offers no 20 tooth 2GT idler, so it has no replacement for the usual 20T 5 mm idler of Voron and similar printers.

A code that is not offered is refused with the reason, in the same words from SolidCraft and from the checker, and with the right code when
there is one. The page's example `AGTFW20-GT3090-4` disagrees with its own table (d = 5) and is refused as such.

## What is modeled

The idler lies along X, from x = 0 to x = W. A plain cylinder at the O.D. (no teeth), two flange discs of diameter F with the clear width A,
the shoulder of diameter E out to the end faces, the bearing seats and one or two bearings as plain rings. With a center bearing the
shoulder that the bearing sits against is at the x = 0 end and the retaining ring side at x = W.

Not modeled or approximate: see `not_guaranteed` in `generator.toml`. In short: teeth, flange lean and thickness, the insides of the
bearings, the retaining ring, the alterations FC / NFC / LFC / RFC and the 8YU sizes.
