# MISUMI electroconductive rubber feet

`misumi.ecrk.rubber-foot` 0.1.0: cone-shaped feet of conductive rubber for equipment, screwed on through the middle. Source: MISUMI FA catalog 2019 US,
p.1537. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><No.>`, for example `ECRKC3225`. The catalog sells them in packages; the model is one foot.

| Type | No. |
| --- | --- |
| ECRKC, with a steel collar | 15, 20, 30, 3225, 3520 |
| ECRK, with a stainless steel washer | 10, 15, 16, 18, 20, 24, 26, 30, 3225 |

That is 14 codes, and `codes.txt` builds all of them. `ECRK3617` is printed too and refused: its outside is a dome, drawn without a size. A code that is
not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker.

## What is modeled

One body on the X axis: the narrow end is at x = 0, the wide end, which goes against the equipment, at x = H.

- **Printed and checked:** height H, wide end D, narrow end D1, the large hole d1 with its depth h from the narrow end, and the hole d through the rest.
- **Left out:** the rounded edge at the narrow end, and the collar or washer in the rubber, both drawn without a size. The hole d is the opening in the
  metal; the model has it straight through the rubber.
- **Not checked:** the material and the allowable load.
