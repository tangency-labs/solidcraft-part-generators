# MISUMI knurled handwheels and knurled knobs (HOK, HBK, HOKP, NOB, NKB, NOBA, NKBA and their types)

Type the ordering code, get the part: 13 handwheel types and 28 knob types from the 2019 US catalog, p.3210 (handwheels) and p.3211 (knobs).
Examples: `HOK50-10`, `HBK50-HC10`, `HBK50-SC12`, `HOKP63-12`, `NOB3-10`, `NOBA4-6-7`, `NKM6`, `NKMS6-MC`.

A code the page does not offer is refused with the reason, and with the right code if there is a near one. `HOK40` without a bore is `HOK40-8`, as
the page says.

- **Not modeled, declared:** knurls (plain cylinders of the printed D), chamfers and rounds, the drill point of the blind bore, the handle screw and
  the small gap at the rim, the relief slot below the bore of the slit types, loose screws.
- **Scaled:** the depth of the cross slit of HOKP and HOKNP, 14.9, 14.9 and 16.1 mm for D 40, 50, 63. It is not printed.
- **Refused as not modeled:** KC (keyway) on every type; SC (square hole) on the types with set screw.

Not built in SolidCraft yet: no check records, preview or proof page. The tests work the recipes out from their numbers.

## Where each letter ends: handwheels, p.3210

Sides: "front" is the rim face away from the hub, where the handle is; "top" is opposite the handle; "right" and "left" are seen from the hub end.

| Letter | From | To |
| --- | --- | --- |
| D | rim, one side | rim, other side (over the knurl) |
| H | front face of the rim | hub end; H = A + S in every row |
| A | front face of the rim | back face of the rim |
| S | back face of the rim | hub end |
| D1 | hub, one side | hub, other side |
| d (H8) | bore wall | bore wall; opens in the hub end |
| Lr | hub end | end of the full bore diameter, inside the rim; the drawn drill point lies beyond it. The front face is closed |
| h | hub end | axis of the set screw |
| M | leader to the set screw thread | one thread, hub outside to bore, top side |
| P | wheel axis | handle axis, bottom side |
| B | handle, one side | handle, other side |
| G | outer end of the handle | front face of the rim (not the end of the handle, which is drawn just before it) |

With slit (HOKP, HOKNP): the bore goes through.

| Letter | From | To |
| --- | --- | --- |
| h1 | hub end | near wall of the cross slit |
| W | near wall of the cross slit | far wall, toward the rim; cut from the top |
| 1.5 | slot wall | slot wall; the slot along the hub is centered on the axis, top side |
| "h/2" | hub end | axis of the clamp screw; read as h1/2, see the questions |
| X | wheel axis | axis of the clamp screw, above the wheel axis |
| Y | center line of the slot | seat of the screw head, left side |
| d1 | seat, one side | seat, other side; opens to the left |
| d2 | leader to the clearance hole | from the seat to the slot, left side |
| M1 | leader to the thread | from the slot to the hub outside, right side |

Alterations: the bore is through, not for the slit types.

| Letter | Reading |
| --- | --- |
| HC | bore diameter (H8), 1 mm steps; 2-M at h, one at the top and one at the right |
| SC | across the flats; the corners point up, down, left and right |
| C | leg along the side of the square, at 45 degrees, at every corner |

## Where each letter ends: knobs, p.3211

"Seat" is the back of the head on a plain knob and the end of the boss on a stepped knob.

| Letter | From | To |
| --- | --- | --- |
| D | head, one side | head, other side (over the knurl) |
| A | outer face of the head | back of the head |
| T | outer face of the head | end of the short boss; plain tapped knobs only |
| H | outer face of the head | end of the boss; stepped knobs; H = A + S in every row |
| S | back of the head | end of the boss; stepped knobs |
| d | boss, one side | boss, other side |
| L | seat | end of the stud: the length outside the seat |
| l | seat | start of the full thread |
| M | stud, or the tapped hole | coarse thread; the tapped hole goes through |
| MC | set screw thread in the boss of NKMS | its axis is S/2 from the end of the boss; one side only |

## Questions for the second reader

1. The clamp screw label reads h/2. At D 40 that is 3.25 mm, and the 8.5 mm seat would break out of the hub end. The drawing shows 5 mm = h1/2. Agreed?
2. The cross slit depth: smallest scaling gives 14.9, 14.9 and 16.1 mm. In the drawing the slit ends about at the bottom of the bore, which would be 15,
   18.5 and 23.5 mm. The page does not say so. Keep the smallest scaling, or refuse the slit types?
3. KC: do the lines of the depth t end where the keyway walls meet the bore, or at the top of the bore?
4. SC on a type with set screw: the note says it comes with one set screw, but no view shows the tap with the square hole. Is that enough to build it?
5. HC on a type without set screw is accepted, as in the page's own example `HBK50-HC10`. HC on a type with set screw (`HOK50-HC10`) is accepted too, with
   the same two threads. Agreed?
