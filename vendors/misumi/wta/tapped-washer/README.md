# MISUMI tapped metal washers

`misumi.wta.tapped-washer` 0.1.0: round washers with a coarse thread from face to face, and optionally two flats for a wrench. Source: MISUMI FA catalog 2019
US, p.2318. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Types | Code | Example |
| --- | --- | --- |
| `WTAB`, `WTAM`, `WTAS` | `<type><D>-<M>-<T>` with T from a list | `WTAB12-6-5` |
| `TWTAB`, `TWTAM`, `TWTAS` | `<type><D>-<M>-<T>` with T in 0.5 mm steps | `TWTAB12-6-5.5` |
| `FWTAC`, `FWTAB`, `FWTAM`, `FWTAA`, `FWTAAB`, `FWTAS` | `<type>-D<D>-M<M>-T<T>` | `FWTAM-D20-M5-T4.5` |

`-WSC<width>` cuts two flats on the last group, from M + 4 to under D in whole millimeters: `FWTAS-D15-M6-T15-WSC10`. It is not offered for D 6 to 8.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker.

## What is modeled

A washer that lies on z = 0 around the Z axis. The flats look toward -X and +X.

- **Printed and checked:** D, T, WSC, and the size and the length of the thread, which runs through.
- **Approximate:** the tap drill. The thread is cosmetic. SolidCraft has no thread M2.6, so a washer with M2.6 has the bore only.
- **Left out:** the two chamfers of the outside edges. The page prints a range for them, C0.2 to 0.5.
- **Not checked:** tolerances, surface roughness, material and surface treatment.

Not built in SolidCraft yet: there are no check records and no preview.
