# MISUMI small diameter locating pins, selectable tip

`misumi.sfst.locating-pin` 0.1.0, from the MISUMI FA catalog 2019 US, p.1617. Every data row in `data/` cites it. Not made, endorsed or
checked by MISUMI.

## Codes

| Group | Example | Flat | Sphere | Taper R | Tapered |
| --- | --- | --- | --- | --- | --- |
| L selectable | `SPKS-D1-L5` | SFKT, SFKS | SPKT, SPKS | none | SXKT, SXKS |
| L configurable | `SXST-D1.5-L5.0-E1.0` | SFST, SFSS, SFSXC | SPST, SPSS, SPSXC, SPSSG, SPSDG | STST, STSS, STSXC | SXST, SXSS, SXSXC |
| L and tolerance | `SPPTP-D0.55-L5.0` | SFFPT, SFPS, SFPXC | SPPT, SPPS, SPPXC | STPT, STPS, STPXC | SXFPT, SXFPS, SXFPXC |

- L selectable: D 1, 1.5, 2, 3 with the printed lengths; E is fixed by D.
- L configurable: D 1.0 to 3.0 in 0.1 mm steps, L 3.0 to 30.0 in 0.5 mm steps.
- L and tolerance: a letter P, Q, R or H behind the type; D 0.50 (or 1.01) to 3.00 in 0.01 mm steps, L 3.0 to 30.0 in 0.1 mm steps.
- E, tapered types: 0.5 to 2.5 in 0.5 mm steps, at most D and at most L - 1. `-CC`: the back chamfer is 0.3 instead of 0.1, D 1.5 or more.

Taper R needs L - 1 of at least 1.85 D - 2.75 R. The alteration GDC is printed but refused, because it is not modeled.

## What is modeled

The pin lies along X as the page draws it: the back end at x = 0, the tip toward +X. L includes the tip.

- **Printed and checked:** D, L, E, the 30 degree cone (the whole angle, as its arc is drawn), SR D/2, R 0.2 or 0.4 tangent to the cone, and the
  chamfers: 0.1 on the back end, and on the tip of the flat type.
- **Read from the drawing:** CC is drawn on one end; the tip end of a flat pin keeps 0.1.
- **Not checked:** tolerances (D by its letter or 0/-0.005, L +0.1/0), roughness, polish, material and hardness.
