# MISUMI cantilever shafts, both ends threaded

FXAC, PFXAC, SFXAC, PHFXAC, FXNAC, PFXNAC, SFXNAC (standard collar), FXBC, PFXBC, SFXBC (stepped) and
LXAC, PLXAC, SLXAC, LXNAC (hex), from the 2019 US catalog, pp.918-919.

Code: `<type><No.>-<Y>-F<F>[-N<N>]-MA<size>[-YKC][-WSC]`, or `-MSC<size>` for fine thread. `-WSC` is not for hex.
Examples: `FXAC12-25-F22-MA8`, `LXNAC10-30-F50-N10-MA6`, `FXAC10-53-F30-MSC10-WSC`.

## What is drawn

x = 0 is the collar face on the mount side; the collar is Y long to +X. The mount thread M runs to -X, M x 1.5 long (or N) with its undercut next to the collar.
The shaft D runs F further, then the end thread MA (MSC: fine), MA x 1.5 long with its undercut (none when D = MA).

No view shows a hole; the center holes the page mentions have no size and are not drawn.

- Printed and checked: D, H, V, B, W, the wrench flat lengths, Y, F, the thread sizes and lengths.
- **Appearance only:** the undercuts, at the middle of the printed ranges.
- Refused: every size and length the page does not list.

See `not_guaranteed` in `generator.toml` for everything left out.
