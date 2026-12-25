# MISUMI idler shafts

`misumi.ws.idler-shaft` 0.1.0: the threaded shafts that carry a resin idler for timing belts, with a hexagon between the bearing seat and the mounting
thread. Source: MISUMI FA catalog 2019 US, p.1429. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`WS010S`, `WS112S`, `WS116S`, `WS122S`, `WS216S` and `WS222S`: 6 codes, and `codes.txt` builds all of them. Any other code is refused with the
reason, in the same words from SolidCraft and from the checker.

## What is modeled

One body on the X axis. From x = 0: the thread M2 (l2 long), the bearing seat D (A long), the hexagon (B long, E across flats) and the thread M1 (l1 long).

- **Printed and checked:** the lengths l2, A, B, l1 and L, the threads M1 and M2, the seat D against its limits, and the hexagon E on all three pairs of flats.
- **Drawn at the middle of the limits:** D is printed -0.03 / -0.06 mm, so it is drawn 0.045 mm below the nominal diameter.
- **Left out:** the chamfers at both ends and the thread run-out, which the page draws without a size.
- **Not modeled:** the two nuts and two spring washers that come with the shaft.
- **Not checked:** material and surface treatment.
