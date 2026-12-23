# MISUMI fine U nuts

`misumi.funt.fine-u-nut` 0.1.0: slotted bearing nuts with a fine thread and a built-in friction ring that keeps them from working loose (FUNT,
FUNTC and FUNTS). Source: MISUMI FA catalog 2019 US, p.1061. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.
Fine U Nut is a registered trademark of Fujiseimitsu Co., Ltd.

## Codes

`<type><M>`, for example `FUNT10`: 36 codes, all of them in `codes.txt`.

| Type | Main body | Sizes M |
| --- | --- | --- |
| `FUNT` | 1018 carbon steel equivalent | 8, 10, 12, 15, 17, 20, 25, 30, 35, 40, 45, 50 |
| `FUNTC` | 1045 carbon steel or equivalent, thermal refined, 22-28 HRC | the same |
| `FUNTS` | 304 stainless steel | the same |

The page lists the three types together beside all 12 sizes and marks no size as unavailable. Any other size is refused with the printed
list. A code that is only spelled differently is answered with the right one: `FUNTM10`, `FUNT08`, `FUNT-C-10`, `FUNT10X0.75`. SolidCraft
and the checker give the same words.

## What is modeled

One body along the X axis: the seat face, which goes against the bearing, at x = 0, and the clamp with the friction ring at x = H.

- **Printed and checked:** the outer diameter D, the seat face diameter D1, the diameter d across the slot bottoms, the slot depth T and width S on all
  four slots, the overall height H, the height h of the main body, and the 30 degree chamfer on the seat side. All are drawn at the nominal
  values; the printed limits (D, D1 and d 0/-0.5, S +-0.2, H +-0.3 to +-1.0) are quoted in the check.
- **Thread:** a plain hole at the nominal size M. The pitch and the accuracy (JIS 6H, class 2) are in the part properties.
- **Appearance, approximate:** the friction ring, the clamp's outer diameter (drawn equal to D1) and opening, and the chamfer on the ring side. The
  page draws them without sizes.
- **Left out:** the small bevel on the clamp's outer edge, which has no size either.

The drawing prints the letter d on two features, the outside and the slot bottoms. The table settles it: d + 2 x T = D in every row, so the
table's d belongs to the slot bottoms.
