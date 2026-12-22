# MISUMI CB, BCB, FB and SFB socket cap screws

Version 0.1.0: hexagon socket head, button head and flat head cap screws from MISUMI's 2019 US catalog, as used in Voron
printers. Every data row in `data/` cites its source in `sources.toml`. No MISUMI CAD or images are included.

## Known defect

The head height and the hex socket are swapped in every code. The catalog drawings letter the head height E and the socket width across flats B; the model uses B as the head height and E as the socket (CB3-12 has a 2.5 mm head and a 3 mm socket; the catalog prints 3 and 2.5).
Every code is affected until the three recipes and `src/check.py` are corrected; `review.toml` has the details.
The text below that calls B the head height and E the socket describes the model, not the catalog.

## Codes

`<type><M>-<L>`: the type, the thread size M in millimeters, a hyphen and the length L in millimeters under the head
(under the head, from its seat to the tip, for `CB` and `BCB`; the overall length including the head for the flat heads
`FB`, `SFB` and `PACK-SFB`, as the catalog draws them).

| Type | Catalog page | Sizes | Codes | Example |
| --- | --- | --- | --- | --- |
| `CB` hexagon socket head cap screw, 4137 alloy steel, black oxide | 2019 US p.2378 | M2 M3 M4 M5 M6 M8 | 110 | `CB3-12` |
| `BCB` hexagon socket button head cap screw, 4137 alloy steel, black oxide | p.2388 | M3 M4 M5 M6 M8 | 43 | `BCB4-8` |
| `FB` hexagon socket flat head cap screw, 4137 alloy steel, black oxide | p.2389 | M4 M5 | 15 | `FB4-10` |
| `SFB` flat head, 304 stainless steel | p.2390 | M3 M4 M5 | 23 | `SFB3-6` |
| `PACK-SFB` flat head, 304 stainless steel, pack of 100 | p.2390 | M2 | 3 | `PACK-SFB2-6` |

Only lengths the catalog prints in its length list for that size are accepted; any other length is refused with the
list the catalog prints. `codes.txt` builds a sample of each size (its shortest, a middle and its longest length, and every
length a Voron printer uses); `tests/test_misumi_cb.py` reads every length. The reader accepts the code in the catalog's
spelling, for example `CB3-12`; it needs the hyphen.

## Voron screws covered

Covered, each by the code in brackets:

- Socket head (SHCS): M2x8 (`CB2-8`), M3x8, 12, 16, 20, 25, 30, 40 and 50 (`CB3-8` and so on), M5x40 (`CB5-40`).
- Button head (BHCS): M3x6, 8, 10, 12 and 25 (`BCB3-6` and so on), M4x6 and M4x8 (`BCB4-6`, `BCB4-8`), M5x10 and M5x30
  (`BCB5-10`, `BCB5-30`).
- Flat head (FHCS): M3x6, 8, 10 and 12 (`SFB3-6` and so on, 304 stainless steel), M2x6 (`PACK-SFB2-6`, a pack of 100).

Not covered, because the 2019 US catalog does not list that length (the offered-codes check): CB M2x6; BCB M3x16, M3x30,
M3x35, M3x40, M5x16, M5x40 and M8x16. MISUMI US's own length lists for BCB stop at M3x25, M5x30 and M8x50 with no 16 mm in
M3, M5 or M8, and its CB M2 list has no 6 mm. The flat head screws the catalog lists in steel (`FB`) start at M4, so the Voron
M3 and M2 flat heads are the stainless `SFB` and `PACK-SFB`. A later MISUMI US edition or the web catalog may list more;
that would be a new data row with its page, not a guess.

## What is modeled

- One revolved body along X with the head's top face at x = -B and the seat at x = 0; the tip is at x = L (`CB`, `BCB`) or
  x = L - B (flat heads). The thread is a plain cylinder at the major diameter M.
- Printed and checked: head diameter A, head height B, hex socket across flats E, thread size M and length L.
  SFB and PACK-SFB print A as a minimum and a maximum and E as a maximum, and the model sits at the maximum of both; the check
  accepts A anywhere inside the printed range and E at or below the printed maximum.
- Appearance, approximate (never checked): the socket depth (60 percent of the head height), the button head's dome, the
  flat head's cone (straight from A to the shank; the printed 45 degree angle is not modeled), the thread helix and any chamfer.
  See `data/appearance.csv`.
- Not modeled: the printed thread pitch, thread length (fully threaded or partly), BCB's C, d and e, masses, hardness and
  strength class (these are in the part's properties as printed).

## Left out

CB M2.5, M2.6, M10 and M12, BCB M2, M2.5 and M10, FB and SFB from M6, PACK-SFB from M2.5 (SFB covers M3 to M5 from the same
dimension table), the stainless SCB and SBCB, the flanged BCBFB and BCBFS, and every other box or pack variant. The 2019 US
catalog is the newest edition MISUMI serves as a text PDF; its current product pages are script-rendered without table text.

- **0.1.1, changed:** a length with a leading zero (`CB3-012`) is refused by the checker as SolidCraft already refused it.
- **0.1.2, changed:** a code that lacks one hyphen is refused with the code it stands for (`CB312: did you mean CB3-12?`), in the same
  words from SolidCraft and the checker. No accepted code changed.

- **0.1.3, changed:** `sources.toml` names E and B as the drawings do, and the CB strength class carries the printed range (12.9 for
  M3 to M12; the page gives no class for M2). No shape or accepted code changed.

Not made, endorsed or checked by MISUMI.
