# MISUMI tapped rollers, straight and crowned

`misumi.rolsn.tapped-roller` 0.1.0: the rollers with two tapped holes for set screws at mid-length, plain or lined, straight or crowned, in 12 types. Source: MISUMI FA
catalog 2019 US, p.1144. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<d>-<L>`, for example `ROLAN30-8-30`: outer diameter 30, bore 8, length 30 mm. `-UDC` at the end changes the lining to antistatic urethane:
`ROUSN50-12-50-UDC`.

| Types | Core | Outside |
| --- | --- | --- |
| `ROLSN`, `ROLAN` | 304 stainless steel, aluminum alloy | straight, no lining |
| `ROUSN`, `ROUAN`, `ROGSN`, `ROGAN`, `ROHSN`, `ROHAN` | same | straight, urethane of Shore A90, A70, A50 |
| `ROCSN`, `ROCAN` | same | crowned, no lining |
| `ROCUSN`, `ROCUAN` | same | crowned, urethane of Shore A90 |

D is 20, 25, 30 (M3), 35, 40 (M4), 50, 60 or 80 mm (M5), with 29 pairs of D and d and the printed lengths, 15 to 100 mm. A code that is not in the catalog is refused with
the reason and the printed list, in the same words from SolidCraft and from the checker.

## What is modeled

A roller along the X axis, one end face at x = 0. The lining is a body of its own.

- **Printed and checked:** D, d and L; the lining of 3 mm; the crown of 0.3 mm on the radius at both ends; the relief d + 1 between the two bore lengths of
  2 x d; the two threads at L/2, one up and one toward the viewer; the clearance holes M + 1 through the lining.
- **Drawn with a choice:** the crown is a circular arc, because no radius is printed. Every roller longer than 4 x d has the relief; the page says that
  there is none in some cases.
- **Not checked:** tap drills (not printed), tolerances, roughness, hardness, material and surface treatment.

The page's list for `-UDC` prints `ROSUSN`, which is no type; it is read as `ROCUSN`, the crowned type that the list leaves out.

## Other generators

The rollers without tapped holes, or with them as the alteration `-MC`, are made by `misumi.rols.roller`.
