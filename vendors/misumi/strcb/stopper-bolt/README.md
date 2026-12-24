# MISUMI stopper bolts, stopper screws and locating bolts

2019 US catalog p.1696 and p.1697. Four designs:

| Design | Types | Code |
| --- | --- | --- |
| strcb-stopper-bolt | STRCB, STRCN, SSTRCB, STRB, STRN, SSTRB, STRCC, STRNCC, SSTRCC, STRC, STRNC, SSTRC | `STRB6-20`, `STRB10-LC41` |
| strcb-stopper-screw | STSCC, STSNCC, SSTSCC | `STSCC10-60` |
| strcb-round-head | STCB, STCBM, SSTCB, STBB, STBBM, STBBS, SSTBB, STCCM, SSTCC, STBC, STBCM, SSTBC | `STCB6-20` |
| strcb-round-tip | STCA, STCAM, SSTCA, STBA, STBAM, STBAS, SSTBA | `STBA10-50` |

The part lies along X: the outer head face (the socket end of a screw) at x = 0, the tip at the far end. A locating bolt comes
with its nut as a second body.

## What is not guaranteed

See `not_guaranteed` in `generator.toml`. In short: cosmetic threads; chamfers without a printed size are scaled from the
drawing; the nut has a plain bore and its place is appearance.

## Refused

M3 other than STRB3 and STRN3; M16 other than STCB, STBB, STCA and STBA; STCC (no such type); lengths a type does not list
(a stopper bolt length between the 5 mm steps is ordered with `-LC`).
