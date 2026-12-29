# MISUMI GBN 2GT (GT2) endless timing belts

Version 0.1.0: the 2GT endless belts of MISUMI's 2019 US catalog (page 1430), 4, 6 and 9 mm wide. 2GT is the GT2 tooth
form with a 2 mm pitch. Every data row in `data/` cites its source in `sources.toml`. No MISUMI CAD or images are included.

## Codes

`GBN<L>-2GT-<W>`: `L` is the circumferential length in millimeters (the catalog's belt number is the same number) and `W`
is the width code the catalog prints, 40, 60 or 90 for 4, 6 or 9 mm. Example: `GBN188-2GT-60`.

| Field | Values | Codes |
| --- | --- | --- |
| length L | the 197 lengths the 2GT table prints, 66 to 994 mm | 197 per width |
| width W | 40 (4 mm), 60 (6 mm), 90 (9 mm) | 591 in all |

Any other length or width code is refused with the list the catalog prints. The catalog prints the three widths once beside
the whole length list, not as a dot per length, so every listed length is accepted in every width. `codes.txt` builds a
sample; `tests/test_misumi_gbn.py` reads every length. The catalog prints the three fields of its example
(`GBN 200 2GT 60`); the hyphens are this generator's spelling.

## Voron belts covered

- GT2 closed belt loop, 6 mm wide, 188 mm: `GBN188-2GT-60`.

Not covered:

- GT2 open belt (cut to length), 6 mm and 9 mm wide: the 2019 US catalog prints open-end belts only in T5, T10, L, H, S5M, S8M
  and AT forms, never 2GT, and prints no 2GT length that can be cut. The closed belt is not that part. A later MISUMI US
  edition or another page would be a new data row with its page, not a guess.

## What is modeled

- One solid straight strip along X from 0 to the printed circumferential length L, the printed total thickness H (1.38 mm)
  along Y and the nominal width along Z.
- Printed and checked: L, H, the width and that L is a whole number of the 2 mm pitch (the printed teeth count).
- Appearance, approximate (never checked): the teeth and tooth height (h 0.75 mm is printed but not drawn), the loop around
  pulleys, the tooth radii and the core wire. See `data/appearance.csv`.
- Not modeled: the materials (stated in the part properties as printed), masses and the operating temperature.

## Left out

The 3GT belts on the same page, every other MISUMI belt and any belt the page does not print. The 2019 US catalog is the newest
edition MISUMI serves as a text PDF; its current product pages are script-rendered without table text.

- **0.1.1, changed:** a belt number with a leading zero (`GBN0188-2GT-60`) is refused by the checker as SolidCraft already refused it.
- **0.1.2, changed:** a code that lacks one hyphen is refused with the code it stands for (`GBN1882GT-60: did you mean GBN188-2GT-60?`), in the same
  words from SolidCraft and the checker. No accepted code changed.

- **0.1.3, changed:** the part number example is cited to p.1431, where it is printed. No part or accepted code changed.
- **0.1.4, changed:** the printed masses are recorded in `data/masses.csv`, as evidence only. No part or accepted code changed.

Not made, endorsed or checked by MISUMI.
