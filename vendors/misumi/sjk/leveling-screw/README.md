# MISUMI screw jacks, leveling screws, leveling bolts and lock nuts

`misumi.sjk.leveling-screw` 0.1.0: parts that set the height of a base plate and leave room for its mounting screw. Source: MISUMI FA catalog
2019 US, pp.1714 and 1715 (`2019_US_1714.pdf`, both pages in one file). Every data row in `data/` cites its page.
Not made, endorsed or checked by MISUMI.

## Codes

| Part | Code | Sizes | Lengths |
| --- | --- | --- | --- |
| Screw jack `SJKB`, `SJKN`, `SJKS` | `<type><B>-<S>[-NR]`, such as `SJKB17-20` | B 17, 19, 24, 27 (M10 to M20) | stroke S 10, 20, 30 |
| Leveling screw, hexagon socket `LVW`, `LVWM`, `LVWS` | `LVW12-20` | M12 to M30 | the printed ones |
| The same, any length `LVFW`, `LVFWM`, `LVFWS` | `LVFW12-23` | M12 to M30 | 1 mm steps in the printed range |
| Leveling screw, wrench flats and washer `LVGB`, `LVGM`, `LVGS` | `LVGB20-40` | M12 to M30 | the printed ones |
| Leveling bolt `LVB`, `LVBM`, `LVBS` | `LVB12-15` | M8 to M30 | the printed ones |
| The same, any length `LVFB`, `LVFBM`, `LVFBS` | `LVFB20-60` | M8 to M30 | 1 mm steps in the printed range |
| Leveling bolt, thick head `LLVBB`, `LLVBM`, `LLVBS` | `LLVBM24-30` | M8 to M30 | 1 mm steps in the printed range |
| Lock nut `LVN`, `LVNM`, `LVNS` | `LVN20` | M8 to M30 | none |

All threads are fine thread. The number in a screw jack code is the width B, not the thread. A code that the pages do not offer is refused
with the reason, in the same words from SolidCraft and from the checker, and with the near code where there is one (`LVW12-12` names
`LVFW12-12`, `SJKB10-20` names `SJKB17`, `LNV20` names `LVN20`).

## What is modeled

Every part lies along X.

- **Screw jack:** two bodies. The nut stands at x = 0 and is S + 10 high; the head of the screw is at the other end, 10 high, with one 5.8 mm
  wrench hole in each flat. Drawn at the shortest printed L, the head on the nut. `NR` adds six wrench holes near the top of the nut.
- **Hexagon socket:** the hexagon B up to H1, a round counterbore of the same B up to H, then the bore d.
- **Wrench flats:** four flats of B over the length T at x = 0, then the thread over L. The washer is a second body.
- **Leveling bolt:** the hexagon head B x T at x = 0, then the thread over L, with the bore d through both.
- **Lock nut:** the hexagon B x T at x = 0, then a round collar of diameter B, 2 high.

## Approximate, and not checked

- Threads are cosmetic. Chamfers without a printed size are left out.
- Screw jack: the length of the screw below the head (scaled from the drawing), the height of the wrench holes in the head (measured from the
  drawing), the depth of all wrench holes and the diameter of those in the nut.
- The neck between the head and the thread of the jack and the bolts, drawn without a size, is left out.
- The corners of the wrench end are drawn at M. The place of the washer is chosen.
- The counterbore of the socket screw and the collar of the lock nut are drawn 0.002 mm smaller than B.
