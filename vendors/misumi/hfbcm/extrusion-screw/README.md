# MISUMI screws for aluminum extrusions

Flat head, button head and truss head screws from MISUMI's 2019 US catalog, pp.2860-2861. Every data row in `data/` cites its
source in `sources.toml`. No MISUMI CAD or images are included.

## Codes

`<type><M>-<L>`: the type, the thread size M in millimeters, a hyphen and the length L in millimeters. `-SET1` after it is the
500-piece pack of the same screw.

| Type | Head and drive | Material, surface | Sizes | L is | Page | Example |
| --- | --- | --- | --- | --- | --- | --- |
| `HFBCM` | flat, hex socket | 4137 alloy steel, trivalent chromate | M3 to M10 | overall, head included | 2860 | `HFBCM4-6` |
| `SHFBS` | flat, hex socket | 304 stainless steel | M3 to M12 | overall | 2860 | `SHFBS5-45` |
| `HFBMB` | flat, hex socket | 4137 alloy steel, black trivalent chromate | M3 to M8 | overall | 2860 | `HFBMB3-12` |
| `HBCBM` | button, hex socket | 4137 alloy steel, 31 HRC min., trivalent chromate | M5 M6 M8 | under the head | 2860 | `HBCBM6-20` |
| `SBCB` | button, hex socket | 302 HQ stainless steel | M4 M6 M8 M10 M12 | under the head | 2860 | `SBCB4-12` |
| `HCBM` | truss, cross recess | carbon steel, bright chromate | M3 to M6 | under the head | 2861 | `HCBM5-12` |
| `SHCBM` | truss, cross recess | 304 stainless steel equivalent | M3 to M6 | under the head | 2861 | `SHCBM3-6` |
| `HCBMB` | truss, cross recess | carbon steel, black trivalent chromate | M4 M5 M6 | under the head | 2861 | `HCBMB4-8` |

Only a type, size and length that the page marks as available are accepted; any other code is refused with the reason. A code that
lacks one hyphen is refused with the code it stands for. Packs follow the pack table on p.2861, which differs from the single item
table: `HFBMB4-10` is offered singly and not as a pack. The pack cells of `SHCBM6` and `HCBMB6` are blank, so those packs are refused.

## What is modeled

- One revolved body along X with the head's end face at x = -E (-H for a truss head) and the seat at x = 0. The tip is at x = L, or
  at x = L - E for a flat head. The thread is a plain cylinder at M.
- Printed and checked: A and E (D and H), B, C of the button heads, L, M and the flat heads' 45 degrees to the axis.
- Flat heads: a 90 degree countersink from the shank and above it a cylindrical rim at A, E - (A - M)/2 high. The drawing shows no
  rim; the printed A, E, M and angle require one.
- Appearance, approximate (never checked): the flat heads' socket depth (60 percent of E), the button head's dome and the truss
  head's dome radius. See `data/appearance.csv`.
- Not modeled: the cross recess of the truss heads (no size is printed, so the head has no drive), the thread helix, pitch and
  length, under-head transitions and chamfers.

Not made, endorsed or checked by MISUMI.
