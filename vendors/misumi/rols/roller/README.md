# MISUMI rollers, straight and crowned

`misumi.rols.roller` 0.1.0: the plain and lined rollers with a through bore, straight or crowned, in 36 types. Source: MISUMI FA catalog 2019 US, p.1142
(types, drawings, sizes) and p.1143 (example, availability, alterations). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<d>-<L>`, for example `ROKS20-8-30`: outer diameter 20, bore 8, length 30 mm. `-MC` at the end adds two tapped holes, `-UDC` changes the lining to
antistatic urethane: `ROUS20-8-30-UDC`. One alteration per code.

| Types | Core | Outside | L |
| --- | --- | --- | --- |
| `ROLB`, `ROLM`, `ROLS`, `ROLA` | 1045 steel (two finishes), 304 stainless steel, aluminum alloy | no lining | printed list |
| `ROKS`, `ROKA`, `ROUS`, `ROUA`, `ROGS`, `ROGA`, `ROHS`, `ROHA` | 304 stainless steel or aluminum alloy | urethane, Shore A95, A90, A70, A50 | printed list |
| `ROMS`, `ROMA`, `ROTS`, `ROTA` | same | antistatic or heat resistant urethane | printed list |
| `ROSS`, `ROSA`, `ROJA`, `RONA` | same | silicone rubber or NBR; D up to 50 | printed list |
| `ROCS`, `ROCA`, `ROCUS`, `ROCUA`, `ROCGS`, `ROCGA`, `ROCHS`, `ROCHA`, `ROCSS` | same | crowned, without or with a lining; `ROCSS` D up to 50 | printed list |
| `ROFUS`, `ROFUA`, `ROFGA`, `ROFHS`, `ROFHA`, `ROFSS`, `ROFCUA` | same | as the types without F | 1 mm steps |

D is 20, 25, 30, 35, 40, 50, 60 or 80 mm, with 29 pairs of D and d. A code that is not in the catalog is refused with the reason and the printed list, in the same
words from SolidCraft and from the checker. When the other type of the same roller has the length, the refusal names its code: `ROUS20-8-27` is offered as `ROFUS20-8-27`.

## What is modeled

A roller along the X axis, one end face at x = 0. The lining is a body of its own.

- **Printed and checked:** D, d and L; the lining of 3 mm; the crown of 0.3 mm on the radius at both ends; the relief d + 1 between the two bore lengths of
  2 x d; with `-MC` the two threads at L/2, one up and one toward the viewer, and the clearance holes M + 1 through the lining.
- **Drawn with a choice:** the crown is a circular arc, because no radius is printed. Every roller longer than 4 x d has the relief; the page says that
  there is none in some cases.
- **Not checked:** tap drills (not printed), tolerances, roughness, hardness, material and surface treatment.

`-MC` is refused for the silicone rubber and NBR linings, because the page draws the holes through a urethane lining only. `-UDC` is accepted for the natural color urethane
types of Shore A90; the page's text names their tapped versions, its example names `ROUS`.

## Other generators

The rollers that always have the tapped holes (`ROLSN`, `ROUSN` and the other types of p.1144) have a generator of their own, `misumi.rolsn.tapped-roller`.
