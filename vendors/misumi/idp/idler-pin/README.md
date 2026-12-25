# MISUMI idler pins

`misumi.idp.idler-pin` 0.1.0: the stepped sleeves that carry the ball bearing of an idler sprocket and are screwed to the machine frame. Source: MISUMI FA
catalog 2019 US, p.1526. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type><bearing No.><S or W>-<A>-<B>`, for example `IDP6000S-16-35`.

| Field | Offered |
| --- | --- |
| type | IDP (carbon steel, black oxide), IDPS (stainless steel, only with S) |
| bearing No. | 6000, 6001, 6201, 6202, 6203, 6204 |
| S or W | one bearing or two |
| A | the printed values, 12 to 30 mm: middle of the bearing at the shoulder to the machine base |
| B | length of the screw that comes with the pin; three lengths for each A, in 5 mm steps |

That is 186 codes for IDP and 93 for IDPS. A code that is not in the catalog is refused with the reason, in the same words from SolidCraft and from
the checker. A code that lacks a hyphen is answered with the code it stands for.

## What is modeled

The pin only, on the X axis: x = 0 is the end with the bearing seat, the thicker part ends at x = L on the machine base.

- **Printed and checked:** the bearing seat V and its length F, the thicker part D, the bore d, the overall length L (A plus the printed value) and A.
- **Left out:** the chamfers of the bore and the outer edges, which the page draws without a size.
- **Not modeled:** the socket head cap screw, the two flat washers, the spring washer and the nut. Their printed sizes are in `data/screws.csv`; the page
  does not print the hexagons and the washer holes. B changes the stored screw, not the pin.
- **Not checked:** the tolerances (F 0/-0.1 mm, V f6), the material and the maximum load.
