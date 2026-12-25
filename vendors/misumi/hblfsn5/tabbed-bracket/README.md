# MISUMI tabbed brackets for 5 series extrusions

`misumi.hblfsn5.tabbed-bracket` 0.1.0: cast aluminum brackets for the 5 series (20 mm) extrusions, with tabs that sit in the slot.
Source: MISUMI FA catalog 2019 US, pp.2692 to 2695; one fact (the tabs of `HBLFSDK5`) from the 2014 catalog, p.2-541. Every data row
in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

| Code | Upright x foot x width | Holes | Tabs | Alterations |
| --- | --- | --- | --- | --- |
| `HBLFSNF5` | 30 x 20 x 20 | dia 5.2: one in each leg | both legs | C, SET, SST, SEU, SSU, SEP, SSP, SEC |
| `HBLFSN5`, `HBLFSNM5`, `CHBLFSN5` | 30 x 30 x 20 | dia 5.3: one in the upright, two in the foot | both legs | C, SET, SST, SEU, SSU, SEP, SSP, SEC |
| `HBLFSN5-4` | 30 x 30 x 20 | as `HBLFSN5`, dia 4.2 for M4 | both legs | C, SET, SST, SEU, SSU, SEP, SSP |
| `HBLFSNB5` | 30 x 30 x 20 | as `HBLFSN5` | both legs | C, SET, SEU, SEP |
| `HBLFSNK5` | 30 x 30 x 20 | as `HBLFSN5`, dia 5.2 | upright only | C, SET, SST, SEU, SSU, SEP, SSP |
| `HBLFSNE5` | 30 x 30 x 20 | as `HBLFSN5`, dia 5.2 | foot only | C, SET, SST, SEU, SSU, SEP, SSP |
| `HBLFSR5` | 28 x 28 x 20 | one slot 5.2 wide in each leg | both legs | C, SET, SST, SEU, SSU, SEP, SSP, SEC |
| `HBLFSSW5` | 45 x 38 x 20 | dia 5.2: two in each leg, in line | both legs | C, SET, SST, SEU, SSU, SEP, SSP |
| `HBLFSSWB5` | 45 x 38 x 20 | as `HBLFSSW5` | both legs | C, SET, SEU, SEP |
| `HBLFSD5` | 30 x 30 x 40 | dia 5.2: two in the upright, four in the foot | both legs | C, SET, SST, SEU, SSU, SEP, SSP, SEC |
| `HBLFSDK5` | 30 x 30 x 40 | as `HBLFSD5` | upright only | none |
| `HBLFSDW5` | 45 x 38 x 40 | dia 5.2: four in each leg | both legs | C, SET, SST, SEU, SSU, SEP, SSP, SEC |

One alteration per code, for example `HBLFSN5-C` or `HBLFSN5-4-SET`. C is an M5 thread through each side wall, 12 from both mounting
faces. The other alterations are screw and nut sets; they are stated in the part properties and are not in the solid.

## Not made

- `HBLFSL5`, `HBLFSLB5`, `HBLFSLM5`: the page prints dia 5.2 and dia 5.3 for the same screw holes.
- `HBLFSNT5`: its cover is printed 33 long in one view and 32 in another, and its wall thickness is not printed.
- `HBLFUD5`: its side view shows a hollow back, and no view prints or shows how wide the hollow is, so it cannot be drawn. A solid one would weigh
  about 103 g against the 76 g printed. No depth is printed for its M5 threads either.
- `HABL5`: a set of two plates and a screw; the hooks, the bends and how the parts sit in each other are not printed.

## Which leg is which

The foot lies on the first extrusion and points toward you, the upright stands behind it. Lengths run from the corner of the two mounting
faces. No bracket has a left or right hand. `HBLFSNK5` and `HBLFSNE5` are not mirror images: both have two holes in the foot and one in
the upright, and only the tabs change legs.

## What is modeled

Printed and checked: leg lengths, width, foot thickness, hole diameters and places, tab height and the leg the tabs are on, the foot slot
of `HBLFSR5`, and the place of the M5 threads, which run from the side face to the pocket. Not printed, scaled from the figure and
marked approximate: side walls, middle rib, free edge, tab places and lengths, and the upright's thickness except on `HBLFSNF5`. The tab width is chosen as 6. Casting draft and
small rounds are left out. On `HBLFSR5` the upright slot is scaled to end at 23.0: the page prints 22.3 for the foot slot only, although its
figure draws both ends at the same distance.
