## What changes for a user

Eleven MISUMI families now carry a second reading of their catalog page (`review.toml`), with the number of holes the page shows for every code.
No part changes shape.

- **Agree with the page (9):** btg, gdt, sgdt, sdrch, idp, ws, rng, tbck, tbcf.
- **Do not agree (2), and stay at Checked:**
  - `drcbw`: the No.40 roller diameter is 7.95 mm in `data/rollers.csv` line 3; p.1514 prints 7.92 mm. The 2060 roller (line 8) is marked published, but no
    2060 chain was found in the catalog pages read. This affects only the look of the tooth gaps.
  - `ecrk`: the drawing shows D1 where the slanted side meets the rounded edge; the model uses it at the narrow face. For ECRK 15 to 3225 the depth h ends at the
    far side of the washer; the model ends it at the near side.

## Not proven

Nothing was built and no check, test or lint was run. The hole counts were not compared with a built part. PROVENANCE.md and the index were not regenerated.
