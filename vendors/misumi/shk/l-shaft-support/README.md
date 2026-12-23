# MISUMI L-shaped cast shaft supports

`misumi.shk.shaft-support` 0.1.0: cast angle blocks that hold the end of a shaft, screwed to a plate through the flange. Source: MISUMI FA catalog
2019 US, p.314 (standard, with slit) and p.315 (side slit, split); the thread pitch is from p.2409. Every data row in `data/` cites its page.
Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>`, for example `SHKSBT8`. D is 8, 10, 12, 16, 20, 25 or 30.

| Types | Shape | Held by |
| --- | --- | --- |
| `SHKLBT`, `SHKLMT`, `SHKLST` | standard | one set screw from the top |
| `SHKSBT`, `SHKSMT`, `SHKSST` | slit from the bore up | one clamp screw along L, counterbored in the right face |
| `SHKWBT`, `SHKWMT`, `SHKWST` | slit from the bore to the right face | one clamp screw from the top |
| `SHKPBT`, `SHKPMT`, `SHKPST` | split into `Base` and `Cap` | two screws from the top |

B is 1045 carbon steel with black oxide, M the same nickel plated, S 304 stainless steel. A type written without its T, a material the page has no
type for and a D that is not listed are refused with the reason.

`misumi.shf.shaft-holder` and `misumi.shsp.bottom-mount-support` make other shaft supports; neither reads these codes.

## What is modeled

The left face of the printed front view is x = 0, the back face y = 0 with the flange toward -y, the mounting face z = 0. The shaft lies along y.

- **Printed and checked:** D, H, H1, L, A, T, S, W, W1, L1, d, M, E, d2, d1, l, C and the R1 edges. The two C1 chamfers are counted, their size is not measured.
- **The left face is machined:** its edges are sharp; R1 is on the right hand edges and the edges along L.
- **Scaled, not checked:** the thread and drill depths below the slit of the side slit and split types (`data/drawing.csv`).
- **Not modeled:** the cast characters on the back (no depth is printed), the screws, tolerances, roughness, material and surface treatment.

## Printed oddities, stated as printed

- **Standard type mass:** the printed mass is 14 to 16 % (D 8 to 16) and 43 to 52 % (D 20 to 30) more than the printed sizes give at 7.85 g/cm3.
  The same calculation agrees within 5 % for the other three types. The standard masses would agree within 2 % with T 12, 16, 20 and W 22, 32, 40,
  the slit type's columns. The page prints T 10, 10, 12 and W 20, 26, 30, and those are built. Check a real part before relying on the standard
  type's T and W.
- **Side slit accessory:** the type table prints a hex socket set screw; the drawing shows a counterbored hole and the photo a cap screw.
- **Counterbore on the R1 edge:** on the slit type D 8 to 16, the side slit D 8 and the split D 8 the counterbore touches the start of the R1
  round at one point.
