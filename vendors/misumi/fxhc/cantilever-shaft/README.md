# MISUMI cantilever shafts, bolt mount with threaded end

FXHC, PFXHC, SFXHC (standard collar), FXJC, PFXJC, SFXJC (stepped) and LXHC, PLXHC, SLXHC (hex), from the 2019 US catalog, pp.930-931.

Code: `<type><No.>-<Y>-F<F>-MA<size>`, or `-MSC<size>` for fine thread, then any of `-YKC`, `-WSC` (not hex), `-APC`.
Examples: `FXHC12-5-F15-MA8`, `FXHC15-20-F22-MSC15-APC`.

"Bolt mount" is one tapped hole M in the outer face of the collar; there is no flange and no bolt circle. A screw from behind holds the shaft.

## What is drawn

x = 0 is the mount face. The collar is Y long, the shaft of diameter D runs F further, then the stud thread MA, MA x 1.5 long with its
undercut (none when D = MA). The tapped hole is M x 1.5 deep. APC adds a pilot of diameter D, 5 long with C0.5, on the mount face.

- Printed and checked: D, H, V, B, W, the wrench flat lengths, Y, F, the stud length, the hole depth, the thread sizes.
- **Appearance only:** the tap drill bore and its flat bottom. The undercut g and f are the middle of the printed ranges.
- Table 1 of the page gives the least Y + F for each M; shorter codes are refused.

See `not_guaranteed` in `generator.toml` for everything left out.
