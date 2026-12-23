# MISUMI spacers, thin and hollow collars, slotted and shaped washers

`misumi.smkb.spacer-washer` 0.1.0. Source: MISUMI FA catalog 2019 US, p.2320 (metal washers KWS, slotted hole washers WL) and p.2321
(thin-walled collars TASC, hollow collars SGP and STPG, spacers SMKB). Every data row in `data/` cites it. Not made, endorsed or
checked by MISUMI.

## Codes

| Family | Code | Example |
| --- | --- | --- |
| Spacers | `SMKB<No>-<L>` | `SMKB2.6-10` |
| Thin-walled metal collars | `TASC<V>-<t>-<L>` | `TASC1-0.5-3.0` |
| Hollow collars | `<SGP, SGPBB, STPG, STPGB, STPGH, STPGHB><No>-<L>[-LKC]` | `SGP6A-45.0` |
| Slotted hole washers | `<WLM, WLS><No>`, with pilot `<WLHM, WLHS><No>` | `WLM5`, `WLHS4` |
| Shaped washers | `<KWSC, KWSB, KWSM, KWSS>-<shape>-D<D>-V<V>[-X<X>]-T<T>[-HH]` | `KWSB-B-D12.0-V5-X5.0-T3.0` |

A code the pages do not offer is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

- **Tubes** (SMKB, TASC, SGP, STPG) lie along X from x = 0 to x = L. The hollow collars have C0.5 on the outer and the bore edges.
- **Washers** (WL, KWS) lie on z = 0 with the axis along Z. The XY view is the front view of p.2320: the slot of shape A opens toward
  -Y, the flat of shape B and the hole of shape E are toward -X, K of the slotted washers runs along Y. The pilot of WLHM and WLHS
  stands 3 mm beyond T.
- Toleranced diameters are drawn at the middle of their limits. See `not_guaranteed` in `generator.toml` for what is left out.
