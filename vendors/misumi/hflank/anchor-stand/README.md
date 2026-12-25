# MISUMI L-shaped anchor stands for aluminum extrusions

`misumi.hflank.anchor-stand` 0.1.0: 200 mm high steel angles that hold an upright extrusion on the floor. Source: MISUMI FA catalog 2019 US, p.2933. Every data
row in `data/` cites its page. Not made, endorsed or checked by MISUMI. The stands with a tube are in `misumi.hftank.anchor-stand`.

## Codes

| Chromate | Black oxide | Width | Slots | Slot width |
| --- | --- | --- | --- | --- |
| `HFLANK6-3030` | `HFLANB6-3030` | 30 | 2 | 7 |
| `HFLANK6-3060` | `HFLANB6-3060` | 60 | 4, 30 apart | 7 |
| `HFLANK8-4040` | `HFLANB8-4040` | 40 | 2 | 9 |
| `HFLANK8-4080` | `HFLANB8-4080` | 80 | 4, 40 apart | 9 |

`-SET` orders the screws and nuts with the stand, for example `HFLANK6-3030-SET`; the stand stays the same.

## How the stand lies

The underside of the foot is z = 0, the back of the upright is y = 0, the foot runs along +Y and the width along X, about x = 0.

## What is modeled

- **Printed and checked:** width, both legs, thickness, anchor hole, slots.
- **Worth knowing:** the corner is sharp, as drawn; the photograph shows a bent plate and the page prints no radius.
- **Not modeled:** screws, nuts and anchor bolts. **Not checked:** mass, material and surface treatment.
