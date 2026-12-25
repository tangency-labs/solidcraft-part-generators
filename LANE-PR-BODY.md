## What changes for a user

Nothing in the parts themselves. Eight MISUMI generators now carry a second reading of their catalog pages: ACH6 slotted shims, ALB and ALB33 L-blocks, ANI, ANL and ANR NC blocks, ARL rough locators and HPSC photo sensor cams.

Each `review.toml` holds a verdict for every dimension row and the number of holes counted on the page. No size, thread, side or direction was found to be wrong.

## Wording to correct (not changed here)

- **ANL:** `README.md:34`, `generator.toml:35` and `src/catalogue.py:125` say p.1926 draws a longer tap drill under the upright leg. The page draws thread and drill ending at the same line, with only the drill point beyond it.
- **ARL:** `README.md:28` and `generator.toml:54` give the slot as about 71 mm long overall. That is right for the 32 mm bars; for the 19 mm bars it is 69.0 to 69.5 mm. The outer bend radii are not printed, and `not_guaranteed` does not say so.
- **ALB:** `not_guaranteed` does not say that the through holes are read from the drawing. The page prints "through" only for the N holes.
- **HPSC:** `generator.toml:35` says the set screws are drawn a quarter turn apart, but not that the angle is not printed. `README.md:35` does.
- **ALB, ANL:** `data/drawing.csv` cites 30.000 for p.1894 and 15.00 for p.1924, where the pages print 30.0 and 15.0. The values are the same.

## Not proven

Nothing was built, measured or previewed, and no checks were run except the review and hole-count rules. No person has reviewed the parts.
