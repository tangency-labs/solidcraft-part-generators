# MISUMI cantilever shafts, bolt mount, with tapped end

FXHB, PFXHB, SFXHB, PHFXHB (standard collar), FXJB, PFXJB, SFXJB (stepped) and
LXHB, PLXHB, SLXHB (hex), from the 2019 US catalog, pp.928-929.

Code: `<type><No.>-<Y>-F<F>-MA<size>[-YKC][-WSC][-APC]`. `-WSC` is not for hex.
Examples: `FXJB12-24-F18-MA6`, `FXHB25-50-F32-MA10-YKC-APC`.

## What is drawn

x = 0 is the collar face on the mount side; the collar is Y long to +X. The tapped hole M opens in the mount face and is M x 1.5 deep. APC adds a pilot of diameter D, 5 long with C0.5, on that face.
The shaft D runs F further to its end face, where the tapped hole MA opens, MA x 2 deep.

The hole in the mount face is dashed in the side view of all three drawings, opening on the left. The hole in the end face is dashed in the side view, opening on the right, and shown as a circle in the end view.

- Printed and checked: D, H, V, B, W, the wrench flat lengths, Y, F, the thread sizes and lengths.
- **Appearance only:** the tap drill bores and their flat bottoms.
- Refused: APC on the sizes where the alteration table names another tapped hole than the size table, lengths that leave less than the printed t, which includes the page's own example FXHB20-17-F25-MA10, every size and length the page does not list.

See `not_guaranteed` in `generator.toml` for everything left out.
