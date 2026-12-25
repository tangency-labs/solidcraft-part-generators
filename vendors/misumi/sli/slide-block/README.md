# MISUMI slide blocks

`misumi.sli.slide-block` 0.1.0: T-shaped steel slide blocks in configurable sizes (SLI, SLD). Source: MISUMI FA catalog 2019 US, p.732. Every data
row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type>-A<A>-B<B>-C<C>-T<T>-L<L>`, for example `SLI-A120-B50-C20-T10-L100`. `SLI` is plain steel, `SLD` is hardened and nickel plated.

| Letter | Range, 1 mm steps | |
| --- | --- | --- |
| A | 50 to 150 | width of the base |
| B | 20 to 80 | overall height |
| C | 5 to 60 | shoulder on both sides |
| T | 5 to 15 | height of the shoulders |
| L | 50 to 150 | length |

B - T must be 5 to 60, A - 2C 20 or more, and L 100 or less when C is over 15.

One alteration may follow:

| Alteration | |
| --- | --- |
| `-SS<mm>-M<size>` | one thread in the end, at A/2 and SS above the bottom |
| `-SQ<mm>-Y<mm>-G<mm>-M<size>` | four threads in the end, SQ from both sides, Y above the bottom, G apart |
| `-JD<mm>-Y<mm>-G<mm>-M<size>` | two threads in the top, JD from its left edge, Y from the front end, G apart |
| `-TM<mm>-F<mm>` | two grooves in the bottom, TM from both sides, F wide, 1.5 deep |

M is 3, 4, 5, 6, 8 or 10; every thread is M x 2 deep. The page asks for at least 0.8 mm (M3 to M5) or 1 mm (M6 to M10) of material between holes and
between a hole and an edge, and a code that leaves less is refused with the place. `JQ` (four threads in the top) is refused: the page cuts off its
thread depth. All refusals read the same from SolidCraft and the checker, and a code that lacks one hyphen is answered with the code it stands for.

## What is modeled

A block as the front view shows it: A along X, B up, the front end at y = 0. The threads of SS and SQ are in the front end.

- **Printed and checked:** A, B, C on both sides, L, T against its limits, every letter of the alterations, the groove depth and the thread depths.
- **Drawn at the middle of the limits:** T - 0.075 mm, because the limits -0.1 to -0.05 leave out the nominal value.
- **Drawn sharp:** the edges, printed as chamfered C0.2 to C0.5.
- **Approximate or left out:** tap drills and the drill beyond the thread depth.
- **Not checked:** other tolerances, surface roughness, material and surface treatment.
