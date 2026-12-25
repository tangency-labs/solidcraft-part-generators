# Second reading of five MISUMI generators

Every size, ordering code and hole count of these five generators was read again from the catalog pages by a reviewer who did not write them. Each folder now has a `review.toml`. No size, model or code reader changed.

| Generator | Pages | Result |
| --- | --- | --- |
| `misumi.hptss6.sheet-bracket` | 2754, 2755 | agrees |
| `misumi.hptss8.sheet-bracket` | 2794, 2795, 2828, 2829 | agrees |
| `misumi.hntl.long-nut` | 2763, 2803, 2838 | agrees |
| `misumi.hfhl.aluminum-profile` | 2884, 2885 | agrees |
| `misumi.hcbv.panel-bracket` | 2899, 2900 | three rows disagree, no table value is wrong |

## To correct in the panel brackets

1. **Bend radii of `HCBV` and `SHCBV`** (`data/bends.csv` lines 2 to 9, `sources.toml` id 3, `generator.toml` line 53). They are scaled against A and B only. Against every size printed in the same direction the smallest results are 2.0 outside and 1.0 inside instead of 3.1 and 1.5, and 0.7 instead of 0.8 inside for No. 5. Appearance only.
2. **Thickness of the foot of `HCBA`, `HCBAB` and `HCBAL`** (`sources.toml` ids 4 and 5, `README.md` line 40, `src/check.py` line 81). The page prints 4 for the upright only. 4 is likely right for the foot too, but it is presented as printed and is not named under `not_guaranteed`.
3. **Inside corner of `HCBA` and `HCBAB`** (`generator.toml` line 56, `README.md` line 44). The drawing shows a small round there; only the rounds at the free edges are named as left out.

Until rows 3, 4 and 5 are settled, the panel brackets stay at Checked.

## Worth a decision

`HFHC1530` and `HFHQ1530` with N6 or N8 are refused. The page limits these holes "when A and B dimensions are 15", which read literally is size 1515 only.

## Not tested

Nothing was built, measured or tested in SolidCraft. The hole counts are the page's numbers and have not been compared with a built part.
