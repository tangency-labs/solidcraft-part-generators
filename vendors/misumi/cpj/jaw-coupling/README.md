# MISUMI jaw couplings, set screw

`misumi.cpj.jaw-coupling` 0.1.1: CPJ (round bores) and CPJK (keyed bores), two hubs and a polyurethane spider, D 14 to 40. Source: MISUMI FA
catalog 2019 US, pp.1116 and 1117. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<spacer>-<d1>-<d2>`, for example `CPJ30-WH-8-10`; d1 is the smaller bore. See `docs/grammar.md`.

| Type | D | Bores |
| --- | --- | --- |
| `CPJ` | 14, 20, 30, 40 | the listed bores, or `LDC`/`RDC` (1 mm steps and 3.175, 4.5, 9, 12.7, 15.875 in the printed range) |
| `CPJK` | 30, 40 | the listed bores, keyed |

**Not made:** D 55, 65, 80 and 104. The table lists their dimensions, but no view on the page is drawn for them, so it does not show where
their set screws are.

## What is modeled

The shaft runs along X; the d1 hub starts at x = 0. In the front view -Y is toward you and Z is up.

- **Printed and checked:** D, L, l, B, F, M, the bores, C on D 40, and on CPJK the keyway b and t.
- **From the views, checked:** the number of set screws and the side each one and each keyway is on, as far as the views agree.
- **Printed, not verified:** C on D 14 to 30, where the view draws the letter on another distance.
- **Approximate:** the jaws, the spider, the tap drill. See `not_guaranteed` in `generator.toml`.
- **Not shown:** the page shows the spider only from the side; whether it has a center opening is not shown and none is modeled.
