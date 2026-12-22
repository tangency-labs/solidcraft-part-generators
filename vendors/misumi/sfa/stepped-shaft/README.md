# MISUMI US stepped shafts and shafts with retaining ring grooves

Version 0.1.1: precision linear shafts from MISUMI's 2019 US catalog with a turned-down step at one or both ends, with or without
threads (pp.246, 250 and 254), and straight shafts with grooves for retaining rings (p.272). Type the ordering code, get the shaft.
Every data row in `data/` cites its page in `sources.toml`. No MISUMI CAD or images are included.

## Codes

| Shaft | After `<type><D>-<L>` | g6 types | h5 types | f8 types | Page |
| --- | --- | --- | --- | --- | --- |
| One end stepped and tapped | `-F-P-M` | `SFAG`, `SSFAG`, `PSFAG`, `PSSFAG`, `RSFAG` | `SFUG`, `SSFUG`, `PSFUG`, `PSSFUG` | `PSFGG`, `PSSFGG` | 246 |
| One end stepped | `-F-P` | `SFAC`, `SSFAC`, `PSFAC`, `PSSFAC`, `RSFAC` | `SFCU`, `SSFCU`, `PSFCU`, `PSSFCU` | `PSCGC`, `PSSCGC` | 246 |
| Both ends stepped and tapped | `-F-P-M-T` | `SFAH`, `SSFAH`, `PSFAH`, `PSSFAH`, `RSFAH` | `SFUH`, `SSFUH`, `PSFUH`, `PSSFUH` | `PSFGH`, `PSSFGH` | 250 |
| Both ends stepped | `-F-P-T` | `SFAJ`, `SSFAJ`, `PSFAJ`, `PSSFAJ`, `RSFAJ` | `SFUJ`, `SSFUJ`, `PSFUJ`, `PSSFUJ` | `PSFGJ`, `PSSFGJ` | 250 |
| One end stepped, both ends tapped | `-F-P-M-N` | `SFAA`, `SSFAA`, `PSFAA`, `PSSFAA`, `RSFAA` | `SFUE`, `SSFUE`, `PSFUE`, `PSSFUE` | `PSFGA`, `PSSFGA` | 254 |
| One end stepped, plain end tapped | `-F-P-N` | `SFNA`, `SSFNA`, `PSFNA`, `PSSFNA`, `RSFNA` | `SFEU`, `SSFEU`, `PSFEU`, `PSSFEU` | `PSNGA`, `PSSNGA` | 254 |
| Retaining ring grooves | `[-NWC]` | `SFAR`, `SSFAR`, `PSFAR`, `PSSFAR`, `RSFAR` | `SFUR`, `SSFUR`, `PSFUR`, `PSSFUR` | `PSFGR`, `PSSFGR` | 272 |

Examples: `SFAG20-400-F25-P16-M10`, `SFAC20-500-F25-P16`, `SFAH20-400-F25-P16-M10-T20`, `SFAJ20-400-F25-P16-T20`,
`SFAA20-400-F25-P16-M10-N10`, `SFNA20-400-F25-P15-N10`, `SFAR20-300`, `SFAR20-300-NWC`. Stepped shafts also take `-LKC` at the end.

The type also gives the material and finish, as part properties: 52100 bearing steel or (`SS`, `PSS`) 440C stainless steel or equivalent for g6
and h5; 1045 or (`PSS`) 304 stainless steel for f8. `P` types are hard chrome plated and `RS` types have low temperature black chrome.

The page prints which D, P, M, N and L go together; the reader
refuses any other combination and names the printed limit.

## What each letter drives

| Letter | On the page's drawing | In the model |
| --- | --- | --- |
| D | diameter of the long section | the shaft from x = 0 to x = L |
| L (stepped) | shoulder to shoulder, or shoulder to the plain end; **not** the overall length, which is Y = F + L + T | the same section |
| F | end face to shoulder of the left step | the step from x = -F to 0 |
| T | shoulder to end face of the right step | the step from x = L to L + T |
| P | diameter of the step, or of both steps | both steps |
| M | thread in the step end, or in both step ends, M x 2 long | bore and thread in those ends |
| N (tapped) | thread in the plain end, N x 2 long | bore and thread at x = L |
| L (grooves) | between the **inner** groove walls, so the shaft is L + 2 x N long | from x = 0 to x = L |
| N (grooves) | shaft end to the inner groove wall | from x = -N to 0, and L to L + N |
| m, d | groove width inside N, and groove root diameter | the grooves next to x = 0 and x = L |

`NWC` leaves out the right groove: L then runs from the inner wall of the left groove to the plain end, and the shaft is L + N long.
`LKC` allows L in 0.1 mm steps with a tighter tolerance; it does not apply when D - P is 2 mm or less.

## What is modeled

- The nominal diameters, the exact lengths, the grooves, the tap bores and cosmetic threads. The check measures each of them on its own faces.
- Tap bores have tap drill size. Their depth of 2.5 x the thread size and their flat bottom are appearance, approximate: the page does not print them.
- Not modeled, and listed as gaps in the check: the tolerances of D, P, L, m and d, the chamfers C and corner radii R (the page
  prints only upper limits), concentricity and perpendicularity.
- The machined steps and grooves have no surface treatment on the real part.

## Left out

- The precision types `VFAG`, `VSFAG`, `VPFAG`, `VPSFAG`, `VRAG`, `VSRAG`, `VFAH`, `VSFAH`, `VPFAH`, `VPSFAH`, `VRAH`, `VSRAH`, `VFAA`, `VSFAA`, `VPFAA`, `VPSFAA`, `VRAA`, `VSRAA`. Their grinding undercuts are printed with upper limits only.
- Every alteration except `LKC` and `NWC`: `WSC`, `FC`, `WFC`, `RC`, `WRC`, `KC`, `WKC`, `NSC`, `MD`, `ND`, `LFC`, `RFC`. For `LLC` (grooves) the
  page moves N to the outer groove wall and prints no length range.
- Codes whose tap bores would meet or go through, and an `N` bore that would run into the step.
- One end stepped with both ends tapped where M x 2.5 + 4 + N x 2.5 + 4 >= Y: the page lets the smaller thread be shorter and does not say by how much.

## Where the page is unclear

- Page 246 gives two different tolerance classes for `SFCU` (g6 or h5), `PSCGC` and `PSSCGC` (h5 or f8). The ordering table is used (h5 and
  f8), which agrees with pages 250 and 254. The offered sizes are the same either way.
- Page 246 prints the thread note as "Mx2=(Y)"; pages 250 and 254 print that the threads take at most Y, which is used.
- MISUMI serves an older file of each page (without `_001` in its name) with shorter length ranges. The newer files are used.

Wrench flats on stepped shafts (`SFPG`, `SFPH` and others) and shafts without steps are in [`misumi.sfj.shaft`](../../sfj/shaft/).

0.1.1 adds the proof page (`tools/proof SFAA35-60-F44-P11-M8-N20`) for the one end stepped, both ends tapped shafts of p.254, with a
dimension line for every letter of that drawing. No part changed.

Not made, endorsed or checked by MISUMI.
