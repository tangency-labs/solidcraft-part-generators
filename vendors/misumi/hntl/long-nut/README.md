# MISUMI long nuts for HFS6 aluminum extrusions

`misumi.hntl.long-nut` 0.1.0: nut bars that slide into slot 8 of 30 mm extrusions, plain or with tapped holes where you need them. Source: MISUMI FA
catalog 2019 US, p.2763. Every data row in `data/` cites its page. Not made, endorsed or checked by MISUMI.

## Codes

| Form | Steel, pre-assembly / post-assembly | Stainless steel | Example |
| --- | --- | --- | --- |
| without holes: `-L` | `HNTLF6` / `HNTALF6` | `SHNTLF6` | `HNTLF6-1800` |
| configurable pitch: `-L-M-N-P-S` | `HNTLP6` / `HNTALP6` | `SHNTLP6` / `SHNTALP6` | `HNTLP6-200-M3-N10-P30-7` |
| configurable hole positions: `-L-M-XA` to `XE` | `HNTLS6` / `HNTALS6` | `SHNTLS6` / `SHNTALS6` | `HNTLS6-1050-M5-XA20-XB105` |

- L: 50 to 2000 mm for the `HNTL` types, 50 to 1000 mm for the `HNTAL` types, in 1 mm steps.
- M: M3, M4, M5, M6.
- N: from the end to the first hole, 5 to L - 5. P: from hole to hole, 2 x M to L - 2 x M. S: 2 to 20 holes. The last hole is held to L - 5 too.
- XA to XE: from the same end to each of one to five holes, 5 to L - 5, in rising order.

| Section | A neck | B width | E | T |
| --- | --- | --- | --- | --- |
| `HNTL` (pre-assembly insertion) | 7.8 | 15 | 5.5 | 6.3 |
| `HNTAL` (post-assembly insertion) | 7.8 | 11.5 | 5.5 | 6.3 |

## Not made

| Part number | Why |
| --- | --- |
| `HNTK6`, `HNTLG6`, `SHNTLG6`, `HNTK8`, `HNTLG8`, `SHNTLG8` | the height of the flange (E) is not printed for the bars with a fixed length |
| `HNTLF8`, `HNTLP8`, `HNTLS8` and their `S`, `HNTAL` and `SHNTAL` forms | p.2803 prints A 5.8 and T 4.1 for them, p.2838 A 9.8 and T 9: both pages show slot 10 and give no reason, so none of the two is guessed |
| `SHNTALF6` | not in the catalog; the refusal names `HNTALF6` |

## How the part lies

The bar runs along +X from x = 0, the end N and XA are measured from. The back is z = 0, the neck points up, the width lies about y = 0.

## What is modeled

- **Printed and checked:** A, B, E, T, L, and the size and place of every hole.
- **Scaled from the drawing, approximate:** the width of the back between the slanted flanks, 7.8 mm (`HNTL`) and 6.0 mm (`HNTAL`).
- **Not modeled:** the thread helix. The holes are through holes at the nominal size M.
- **Not checked:** material and surface treatment.
