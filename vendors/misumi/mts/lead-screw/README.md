# MISUMI lead screws with stepped ends

`misumi.mts.lead-screw` 0.1.0: lead screws with one step at one end and two at the other, right-hand, left-hand, or both hands on one screw.
Source: MISUMI FA catalog 2019 US, pp.826 and 827. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Types | Thread | After `<type><D>-<L>` | Example |
| --- | --- | --- | --- |
| `MTSRK`, `MTSBRK`, `RMTSRK`, `MTSTRK` | right-hand | `-F-R-T-Q-S-E` | `MTSRK16-456-F37-R10-T20-Q12-S10-E9` |
| `MTSLK`, `MTSBLK`, `RMTSLK`, `MTSTLK` | left-hand | `-F-R-T-Q-S-E` | `MTSLK16-456-F37-R10-T20-Q12-S10-E9` |
| `MTSWKA`, `MTSBWKA`, `RMTSWKA` | left-hand and right-hand, 80 mm apart | `-F-R-T-Q-S-E-X` | `MTSWKA16-456-F37-R10-T20-Q12-S10-E9-X150` |
| `MTSYKA`, `MTSBYKA` | the same, precision, 30 mm apart | `-F-R-T-Q-S-E-X` | `MTSYKA16-456-F37-R10-T20-Q12-S10-E9-X150` |
| `MTSWKB`, `MTSBWKB`, `RMTSWKB` | as W, the double step at the left-hand thread | `-F-E-G-V-S-R-X` | `MTSBWKB20-582-F10-E10-G15-V12-S25-R15-X200` |
| `MTSYKB`, `MTSBYKB` | as Y, the double step at the left-hand thread | `-F-E-G-V-S-R-X` | `MTSYKB20-582-F10-E10-G15-V12-S25-R15-X200` |

Plain types are 1045 carbon steel, `B` is black oxide, `RMTS` is low temperature black chrome plating, `MTST` is 303 stainless steel.

## What each letter drives

The screw lies along X with the left end of the page's drawing at x = 0. **L is the overall length, every step included.**

| Letter | One-thread and A types | B types |
| --- | --- | --- |
| R | single step, left end | single step, right end |
| F | length of R | length of E |
| Q or V | Q: right, the step at the thread | V: left, the step at the thread |
| T or G | T: length of Q | G: length of V |
| E | right end | left end |
| S | length of E | length of R |
| X | left thread, left-hand | left thread, left-hand |

What is left of L is the thread: all of it on the one-thread types, the right-hand thread on the others.

## Limits the reader checks

- D, L, R, Q and V from the size tables; E from Q/2 to Q - 1 (V on the B types).
- F, G, T and S from 2 mm to 5 x the diameter of their own step; on the one-thread types 7 x for a step below 10 mm.
- X and Y inside half of the longest bar. The page prints no smallest thread length for the one-thread types and for Y; 1 mm is accepted.
- `RMTS` types: D to 32 and L to 1000. `MTSTRK`: not D 22, 36, 40, 50. `MTSTLK`: also not 25, 28, 32. Y types: D 14, 16, 20, 25, 28, 32.

## What is modeled

- **Printed and checked:** every step diameter and length, L, D, the 80 mm center, R0.3 at the foot of each step, and the end each step is on.
- **Appearance, approximate:** the thread is a plain cylinder of diameter D; the 80 mm center of the W types is drawn at D less the pitch. The
  page draws it narrower and prints no diameter.
- **In the part properties only:** hand, pitch and extent of each thread. Right-hand and left-hand screws have the same solid, and on the Y types
  the 30 mm between the threads have the diameter of the threads.
- **Left out:** the bevels at the ends and at the threads (drawn without a size), h7, pitch errors, surface roughness.
- **Refused as not modeled:** the alterations of p.827 (flats, ring grooves, wrench flats, tapped holes, bearing nut threads, squares, keyways).
  Their conditions are on p.819, which is not published.

There is no `tools/proof` page: p.826 has no end view or section to lay over the model.
