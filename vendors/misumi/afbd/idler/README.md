# MISUMI smooth idlers with bearings

`misumi.afbd.idler` 0.1.0: the smooth rollers that turn or tension a belt on its back, with their ball bearings pressed in (AFBD without
flanges, AFDF with flanges, each in four materials). Source: MISUMI FA catalog 2019 US, p.1428; the outer diameter of the bearings from p.1028
and p.1025. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`<type><W>-<D>` has one bearing in the middle, for example `AFBD9-20`. `<type><W>-<Nominal>` has a bearing at each end, for example
`AFBD11-15`. Where both exist with the same W and D, the catalog marks the second with a W: `AFBD9-20` has one bearing, `AFBD9-20W` has two.

| Types | Material | One bearing | Bearing on both sides |
| --- | --- | --- | --- |
| `AFBD`, `AFDF` | 2000 series aluminum alloy, clear anodize | 16 sizes | 24 sizes |
| `BFBD`, `BFDF` | 1045 carbon steel or equivalent, black oxide | 9 sizes | - |
| `MFBD`, `MFDF` | 1045 carbon steel or equivalent, electroless nickel plating | 9 sizes | - |
| `SFBD`, `SFDF` | 304 stainless steel | 9 sizes | - |

That is 134 codes. A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker, and with
the right code when there is a near one: `AFBD11-20W` is answered with `AFBD11-20`, `BFBD9-20` with `AFBD9-20`.

## What is modeled

The roller (`Idler`) and each bearing (`Bearing 1`, `Bearing 2`) are bodies of their own, along the X axis. x = 0 is the end face drawn on the
left of the page. With one bearing, that is the side of the shoulder; the bearing goes in from the other side.

- **Printed and checked:** W, D, F, A, S, d and B, each at the feature its lines end at on the page; the bearing's outer diameter; the side of
  the shoulder.
- **Appearance, approximate:** the thickness and lean of the flanges and the shoulder that carries them (measured from the drawing of
  AFDF16-40, used for every size), the opening beside the bearing, and the bearing itself, which is a plain ring.
- **Left out:** the retaining ring and its groove (no size on the page; the ring is not named on the part) and all edge breaks.

The page heads the column of flanged aluminum idlers in the first table AFBD; it is read as AFDF, as in the rest of the page.

## Not in this generator

The resin idlers `TPBSN` and `TPCFN` (p.1429) are refused as not modeled. The idler shafts `WS` on the same page are another product.
