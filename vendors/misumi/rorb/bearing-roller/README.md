# MISUMI rollers with bearings, straight and crowned

`misumi.rorb.bearing-roller` 0.1.0: plain and lined rollers with a ball bearing in each end, straight or crowned, in 39 types. Source: MISUMI FA catalog 2019 US, p.1148 (types,
drawings, sizes) and p.1149 (examples, availability, alterations). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><No.>-<L>`, for example `RORUS40-30`: outer diameter 40, length 30 mm. The bearing follows from the No.; `35A`, `40A` and `50A` have the same outer diameter as 35, 40 and 50 and a
smaller, stronger bearing. `-UDC` at the end changes the lining to antistatic urethane, `-SB` the bearings to stainless steel: `RORNS40-50-SB`. One alteration per code.

| Types | Core | Outside | L |
| --- | --- | --- | --- |
| `RORB`, `RORM`, `RORS`, `RORA` | 1045 steel (two finishes), 304 stainless steel, aluminum alloy | no lining | printed list |
| `RORKS`, `RORKA`, `RORUS`, `RORUZ`, `RORUA`, `RORUP`, `RORGS`, `RORGA`, `RORHS`, `RORHA` | 304 stainless steel, aluminum alloy, `RORUP` MC nylon | urethane, Shore A95, A90, A70, A50 | printed list |
| `RORSS`, `RORSA`, `RORJS`, `RORJA`, `RORWS`, `RORTS`, `RORTA`, `RORNS`, `RORNA` | 304 stainless steel or aluminum alloy | silicone rubber, heat resistant urethane or NBR | printed list, above 50 only with No. 50 |
| `ROCRB`, `ROCRM`, `ROCRS`, `ROCRA`, `ROCRUS`, `ROCRUA`, `ROCRGS`, `ROCRGA`, `ROCRHS`, `ROCRSS` | as above | crowned, without or with a lining | printed list, above 50 only with No. 50 |
| `ROFRUS`, `ROFRUA`, `ROFRGA`, `ROFRHA`, `ROFRSS`, `ROFRTS` | as above | as the types `ROR` | 1 mm steps; No. 50 up to 50, No. 50A from 51 |

The No. is 25, 30, 35A, 35, 40A, 40, 50A or 50, without a lining also 20; `RORUP` has no A sizes. A code that is not in the catalog is refused with the reason and the printed list, in the
same words from SolidCraft and from the checker. When the other type of the same roller has the length, the refusal names its code: `RORUS25-27` is offered as `ROFRUS25-27`.

## What is modeled

Three or four bodies along the X axis, one end face at x = 0: the core, a bearing in each end and the lining.

- **Printed and checked:** D and L; the lining of 3 mm; the crown of 0.3 mm on the radius at both ends; the hole dh; the seats D1 of depth B; both bearings d x D1 x B and their places.
- **Drawn with a choice:** the crown is a circular arc, because no radius is printed.
- **Simplified:** a bearing is one plain ring.
- **Not checked:** tolerances, roughness, hardness, material and surface treatment.

## Other generators

The rollers with a through bore are made by `misumi.rols.roller`, the press-fit rollers with bearings by `misumi.rorusp.bearing-roller`.
