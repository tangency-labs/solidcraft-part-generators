# MISUMI bottom mount shaft supports, machined

`misumi.shsc.shaft-support` 0.1.0: rectangular shaft supports with mounting taps in the bottom face, clamping the shaft with a set screw or a
slit. Source: MISUMI FA catalog 2019 US, pp.318-319; the thread pitch is from p.2409. Every data row in `data/` cites its page. Not made,
endorsed or checked by MISUMI.

## Codes

`<type><D>-<H>`, for example `SHBM16-25`: shaft diameter 16, height of the shaft axis 25 mm. Only the listed H are offered.
`<type><D>-HC<height>`, for example `SHBM16-HC35.6`: another height in 0.1 mm steps, H min < HC < H max (standard types only).

| Types | Shape | Materials | D |
| --- | --- | --- | --- |
| `SHSC`, `SHBM`, `SHSB`, `SHSA` | set screw | carbon steel (black oxide, nickel plated), stainless steel, aluminum | 8 to 40 |
| `SHSCN`, `SHBMN` | wide set screw | carbon steel | 10 to 40 |
| `SHSBB`, `SHSBM`, `SHSBS`, `SHSBA`, `SHSBK` | slit | carbon steel, stainless steel, aluminum (clear or black anodize) | 8 to 40 |
| `SHSBBN`, `SHSBMN`, `SHSBSN` | wide slit | carbon steel, stainless steel | 10 to 40 |

The aluminum types are thinner from D 18 (T printed in parentheses). The wide D 30 to 40 have two screws and four mounting taps; their accessories are two screws (set screws on the set screw type),
as the note beside each wide table says.
A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

The shaft lies along X, the mounting face is z = 0, the back face x = 0. The front view of the page is seen from +X; its right side is +Y.

- **Printed and checked:** D, H (or HC), H1, L, T, L1; the mounting taps M1 with thread depth M1 x 1.5; the set screw thread M; for the slit
  types C, E, d, d1, l and the screw thread M with its depth.
- **Drawn, not dimensioned:** the slit centered on the bore axis; the counterbore in the right leg and the tap in the left leg.
- **Threads** are cosmetic on bores of tap drill size. The bores end flat at the printed thread depth: the deeper drill drawn has no number.
- A printed screw depth longer than the leg (slit D 8 and D 10, wide D 20) runs out of the left side face.
- **Not modeled:** the screws, tolerances, surface roughness, material and surface treatment.
