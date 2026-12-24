# MISUMI flanged centering pins

`misumi.cmpa.centering-pin` 0.1.0, from the MISUMI FA catalog 2019 US, p.1634 (lower half). Every data row in `data/` cites it. Not made,
endorsed or checked by MISUMI.

## Codes

`CMPA-D5.0-P7.0-L9.0-B1.5`, or with a tap in the head `CMPA-D6.0-P7.0-L9.0-B1.5-NTP`. Types CMPA, BCMPA, SCMPA; every size in 0.1 mm steps.

| P (head) | D (shank) | L | B | C |
| --- | --- | --- | --- | --- |
| 3.0 to 10.0 | 2.0 to 9.0 | 5.0 to 20.0 | 1.0 to 20.0 | 0.2 |
| 10.1 to 25.0 | 9.0 to 24.0 | 5.0 to 20.0 | 1.5 to 20.0 | 0.5 |
| 25.1 to 40.0 | 15.0 to 39.0 | 5.0 to 20.0 | 2.0 to 20.0 | 1 |

The page also asks for D at most P - 1, L at most 5 times D and B at most 5 times P. NTP: D 6.0 to 10.0 M3, to 15.0 M4, to 20.0 M5, to 28.0 M6,
to 39.0 M8. A code outside these limits is refused with the range that applies.

## What is modeled

The pin lies along X as the page draws it: the shank toward -X, the outer face of the head at x = 0.

- **Printed and checked:** D, P, L, B, both chamfers C (the shank end and the outer edge of the head), the thread size, its depth and the end it opens to.
- **Chosen:** the tap drill under the thread, and its flat end at the printed thread depth. When the pin is shorter than Mx3 the thread runs
  through. The page says the pilot hole may go through when L + B is at most Mx5; a pin between Mx3 and Mx5 is drawn with a blind hole.
- **Not modeled:** the relief groove under the head and the center holes, drawn without a size.
- **Not checked:** tolerances (D and P g6, L and B 0/-0.1), concentricity, roughness, material and surface treatment.
