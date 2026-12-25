# MISUMI spacer blocks

`misumi.bltb.spacer-block` 0.1.0: rectangular riser blocks with two tapped or two through holes, for example under a toggle clamp. Source: MISUMI FA
catalog 2019 US, p.2228. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Types | Holes | Code | Example |
| --- | --- | --- | --- |
| `BLTB`, `BLTM`, `BLTA` | tapped M in both end faces | `<type><No.>-<A>-<B>` | `BLTB4-38-25` |
| `BLHB`, `BLHM`, `BLHS` | through holes N | `<type><No.>-<A>-<B>` | `BLHM8-60-30` |
| `FLTB`, `FLTM`, `FLTA`, `FLTS` | tapped, outside sizes and hole position chosen | `<type><No.>-<A>-<B>-<X>` | `FLTM6-78-35-30` |
| `FLHB`, `FLHM`, `FLHA`, `FLHS` | through, outside sizes and hole position chosen | `<type><No.>-<A>-<B>-<X>` | `FLHS4-41-49-12` |

The last letter is the material: `B` 1018 carbon steel with black oxide, `M` the same nickel plated, `A` 6063 aluminum alloy, `S` 304 stainless steel. The number is
4, 5, 6 or 8, the size of the thread. A is one of 32, 38, 60, 75, 100 and 125 mm, or 32 to 125 mm in 1 mm steps on the `FL` types. B is
15 to 80 mm for tapped blocks and 10 to 50, 60 or 80 mm with through holes, in steps of 5 mm, or 1 mm on the `FL` types. `-NC` leaves out the taps of one side.

A code that the page does not offer is refused with the reason, in the same words from SolidCraft and the checker. `BLTS` and `BLHA` are dashes in the type table
and are not read; the same parts are offered as `FLTS` and `FLHA`.

## What is modeled

A block that stands on z = 0: A along X from x = 0, T along Y about y = 0, B up along Z.

- **Printed and checked:** A, B, T; the two holes X from the side faces and in the middle of T; N; the size and the depth, M x 2, of each thread, and the
  faces it opens on.
- **Taps and pilots that go through:** for B up to M x 4 the threads run from face to face; for B up to M x 6 the tap drill does. Both notes stand on the page.
- **NC:** the taps of the upper end face stay, as in the figure of the alteration.
- **Approximate:** the tap drills. Threads are cosmetic.
- **Left out:** the drill beyond the thread depth of a blind hole, and its point. They are drawn without a size.
- **Not checked:** tolerances, parallelism, surface roughness, material and surface treatment.

Not built in SolidCraft yet: there are no check records and no preview.
