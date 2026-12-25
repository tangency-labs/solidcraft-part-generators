# MISUMI raised tracks and channels for conveyor chain

`misumi.gdt.chain-rail` 0.1.0: the plastic rails a roller chain runs on (raised track, GDT) or in (channel, GDC). Source: MISUMI FA catalog 2019 US,
p.1533. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><No.>-<L>`, for example `GDT50-450`. The number is the chain number, 40, 50 or 60; L is 450, 950 or 2000 mm. That is 18 codes, and
`codes.txt` builds all of them.

A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker. A code that lacks the hyphen is
answered with the code it stands for: `GDT50450` with `GDT50-450`.

## What is modeled

The rail stands on its flat base at z = 0 and runs along X from x = 0; the rib or the open slot points to +Z.

- **Raised track, printed and checked:** rib width A and height B, base width C, overall height D, length L.
- **Channel, printed and checked:** from the open top down, the slot E wide to the depth B, the pocket F wide to the depth G and the groove A wide to the
  depth H; overall width C, overall height D, length L.
- **Not checked:** the material, and the mass per meter: the page prints no density. The printed 0.36 kg/m of GDT60 is about twice what its section
  gives with the density the other five sizes share (0.93 to 0.95 g/cm3).

The same page lists rails inside an aluminum or steel C-channel (`GDTC`, `GDCC` and others). They are not part of this generator.
