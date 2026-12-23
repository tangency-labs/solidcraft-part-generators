# MISUMI rotary shafts with one stepped end

`misumi.sfrhp.stepped-rotary-shaft` 0.1.0: round shafts with a thinner step at one end, D 6 to 50 mm. Source: MISUMI FA catalog 2019 US, p.870
(types, drawing, tolerances, sizes) and p.871 (available types, part number example, alterations), file `2019_US_0870_002.pdf`, the newest one.
Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><D>-<L>-F<F>-P<P>`, for example `SFRHP25-200-F25-P15`: diameter 25, thick part 200 mm long, step 25 mm long and 15 mm thick. The whole
shaft is F + L = 225 mm long.

| Types | Limits of D / P | Material and finish | D |
| --- | --- | --- | --- |
| `NSFRMHP`, `SFRMHP`, `PSFRMHP`, `SSFRMHP` | h9 / h7 | 1045 steel plain, black oxide, nickel plated; 304 stainless | 6 to 35 (stainless from 8) |
| `NSFRMGP`, `SFRMGP`, `PSFRMGP`, `SSFRMGP` | h9 / g6 | the same four | 6 to 35 (stainless from 8) |
| `NSFRHP`, `SFRHP`, `PSFRHP`, `SSFRHP` | h7 / h7 | the same four | 6 to 50, not 13, 16, 18, 22 |
| `NSFRP`, `SFRP`, `PSFRP`, `SSFRP` | g6 / g6 | the same four | 6 to 50 (stainless not 13, 16, 18, 22) |
| `HFRP` | g6 / g6 | 4137 alloy steel, black oxide | 15, 20, 25, 30, 35, 40, 50 |

- L in 0.1 mm steps: from 15 mm (D up to 16), 24 mm (D 17 to 30) or 40 mm (D 35 and more), up to 498, 798, 898 or 998 mm.
- F in 0.1 mm steps: from 2 mm to five times P. F + L is at most 500, 800, 900 or 1000 mm.
- P in whole mm: from the smallest value printed for D to 1 mm less than D.

One alteration can follow:

| Code | What it does | Where |
| --- | --- | --- |
| `-SC<n>` | two parallel wrench flats, their width and length printed for each D | they start n mm from the shoulder; 0 is allowed |
| `-UC<n>` | slit cam groove around D, D 12 and smaller | it starts n mm from the shoulder; from 1 |
| `-LKC` | tighter tolerance of L, L less than 800 mm | no change of shape |
| `-CKC` | concentricity 0.02 mm, not for h9 types, L up to 450 (D up to 22) or 600 mm | no change of shape |

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker. A D that is missing in one
type is answered with the types of the same material and finish that have it. A missing hyphen, or P written before F, is answered with the right
code.

## What is modeled

A shaft along the X axis, the end face of the step at x = 0, the shoulder at x = F, the plain end at x = F + L.

- **Printed and checked:** L, F, F + L, D, P; C0.5 on the end of the step and on both ends of D; R0.2 in the corner of the step; the place, length
  and width of the wrench flats; the place, width and root diameter of the groove.
- **Drawn at the nominal size:** D and P. Their printed limits are in the part's properties. The g6 limits leave the nominal size out.
- **A choice inside the printed limit:** when D - P is 2 mm or less the page prints C0.2 or less at the shoulder; 0.2 mm is drawn.
- **Not checked:** the limits, roughness, circularity, straightness, perpendicularity, concentricity, material and finish.

## Left out

These alterations are printed on p.871 and refused, each with its reason:

- `KC`, `WKC`, `KZ`, `PKC`, `PP`, `PV` (keyways) and `TL`, `TR`, `TF` (ring grooves): their sizes are on p.853, which this generator does not use.
- `FC`, `WFC`, `SFC` (set screw flats): the page prints no smallest distance from the shoulder and no limit against L.
- `PFC` (flat on the step): no depth is printed.
- `CD`, `CP` (larger chamfers): the page does not say how they fit the shoulder or a short step.
- More than one alteration in a code.

## Other generators

Straight rotary shafts of D 5 (`SFR5`) are `misumi.sfr.rotary-shaft`. Precision linear shafts with steps (`SFAC`, `SFAJ` and others) are
`misumi.sfa.stepped-shaft`.
