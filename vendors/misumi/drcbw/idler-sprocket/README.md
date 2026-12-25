# MISUMI idler sprockets with hub and two bearings

`misumi.drcbw.idler-sprocket` 0.1.0: idler sprockets that run on two ball bearings pressed into the hub, one flush with each end. Source: MISUMI FA catalog
2019 US, p.1527 (35B to 60B) and p.1528 (double pitch). Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

`<type><No.>-<number of teeth>`, for example `DRCBW50-20`, `DRCSBW40-25` or `DRCBW2040-23`. The number is the chain number.

| No. | Teeth |
| --- | --- |
| 35 | 10, 12, 13, 14, 15, 16, 18, 20, 21, 25, 32 |
| 40 | 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 24, 25, 26 |
| 50 | 12, 14, 15, 17, 18, 20, 24, 28 |
| 60 | 12, 14, 15, 17, 19, 20, 22, 25, 30 |
| 2040 | 21, 23, 25 |
| 2050 | 19, 21, 25 |
| 2060 | 19, 25 |

DRCBW (carbon steel, black oxide) comes in all 50 sizes, DRCSBW (304 stainless steel) in the 33 sizes of 35, 40 and 50. That is 83 codes, and `codes.txt`
builds all of them. A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from the checker. A code that
lacks the hyphen is answered with the code it stands for.

## What is modeled

Three bodies on the X axis: the sprocket and its two bearings. The toothed plate starts at x = 0, the hub goes toward +X.

- **Printed and checked:** the number of teeth, the pitch circle Dp, the outside Do, the plate width T, hub diameter H and overall length L, the bore Dh
  between the bearings, the seats D1 and their depth b, and the bearings' bore d.
- **Appearance only:** the tooth form. Each gap is a roller seat on Dp with the roller diameter the catalog prints for the chain, with flanks at a
  chosen 30 degrees. No 2060 chain is printed; 2060 gets the roller of 60. The rounded sides of the teeth are left out.
- **Left out:** the groove on the hub of 35-10, 35-12, 35-13, 40-10, 40-11, 40-12 and 50-12, and the fillet between plate and hub. These pages give no
  size for them.
- **Simplified:** the bearings are plain rings.
- **Not checked:** material and surface treatment.
