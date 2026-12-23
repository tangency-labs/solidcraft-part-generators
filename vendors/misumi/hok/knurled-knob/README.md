# MISUMI knurled handwheels and knurled knobs

`misumi.hok.knurled-knob` 0.1.0: handwheels with a knurled rim (HOK, HBK and their types, HOKP and HOKNP with slit) and knurled knobs with a
threaded stud or a tapped hole (NOB, NKB, NOM, NKM and their types, thin and thick). Source: MISUMI FA catalog 2019 US, p.3210 (handwheels) and
p.3211 (knobs). Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

| Code | Example | Types | Sizes |
| --- | --- | --- | --- |
| `<type><D>-<d>` | `HOK50-10` | with set screw: HOK, HOKW, HOKS, without handle HOKN, HOKNW, HOKNS; without: HBK, HBKW, HBKN, HBKNW, HBKNS | D 40, 50, 63, 80; the small d (6, 8, 10, 12) for HOK and HOKN only |
| `<type><D>-HC<d>` | `HBK50-HC10` | the same | bore in 1 mm steps in the printed range, through, two set screw threads |
| `<type><D>-KC<d>` | `HOK50-KC12` | the same | the listed bores with keyway, through, one set screw thread above the keyway |
| `<type><D>-SC<n>` | `HBK50-SC12` | the same | square hole in 1 mm steps in the printed range, through; types with set screw keep it |
| `<type><D>-<d>` | `HOKP63-12` | with slit: HOKP, HOKNP | 40-8, 50-10, 63-12 |
| `<type><M>-<L>` | `NOB3-10` | NOB, NOOS, NOBB, NOOSF, stepped NKB, NKOS, NKBB, NKOSF | M3 to M10; stock L, or 1 mm steps for the F types |
| `<type><M>-<L>-<A>` | `NOBA4-6-7` | thick: NOBA, NOOSA, NOBAB, NOOSAF, stepped NKBA, NKOSA, NKBAB, NKOSAF | the printed head thicknesses A |
| `<type><M>` | `NOM6` | tapped: NOM, NOMS, NOMB, stepped NKM, NKMS, NKMB | M3 to M10 |
| `<type><M>-<A>` | `NOMA4-7` | thick, tapped: NOMA, NOMSA, NOMAB, stepped NKMA, NKMSA, NKMAB | the printed head thicknesses A |
| `NKMS<M>-MC` | `NKMS6-MC` | NKMS | M6, M8, M10; set screw thread in the boss |

Without d, the page gives 8, 10, 12 or 16 mm: `HOK40` is `HOK40-8`. Three examples on the page are set with a digit zero (H0K40); the type tables
print the letter O, and only the letter is read. Other codes are refused with the reason, in the same words from SolidCraft and from the checker.

HC, KC and SC are not made on the slit types (the page says they do not apply).

## What is modeled

The axis is X. The outer face of the head or rim is at x = 0 and the boss points to +X. On a handwheel the set screw or slot is on top (+Z), the
handle below (-Z) and in front of the rim (x below 0).

- **Handwheels, printed and checked:** D, H, A, S, D1, the bore d and its depth Lr from the hub end (the front face is closed), the set screw thread M
  at h from the hub end, the handle B, G and P. HC: bore through, threads on top and at the right seen from the hub end. SC: across the flats, corners
  up, down, left and right with their C; a type with set screw keeps it on top, at h, where it meets a corner (the page does not draw the two
  together). KC: bore through, the keyway on top with its width b and its depth t from where its walls meet the bore, one set screw thread. With slit: bore through, h1, W, 1.5, X, Y, d1, d2 and M1.
- **Knobs, printed and checked:** D, A, d, S and H (stepped), T (tapped without step), L from the back of the head (stepped: from the end of the
  boss), l, the thread M, and the MC thread at S/2 from the boss end. Tapped knobs are tapped through.
- **Scaled, not printed:** the depth of the cross slit of HOKP40 and HOKNP40, 14.9 mm from the top of the hub.
- **Not made:** the cross slit of D 50 and 63. Its depth is not printed, and the scaled values (14.9, 16.1 mm) do not fit the drawing, which ends the
  slit at the far wall of the bore: these parts have the slot along the hub and the screw holes, but no cross slit, so they would not clamp.
- **Read from the drawing:** the clamp screw sits in the middle of h1. The label says h/2, which would put its seat through the hub end.
- **Approximate:** tap drill diameters.
- **Left out:** knurls (the head and rim are plain cylinders of the printed D), chamfers and rounds, the drill point of the blind bore, the handle
  screw and the small gap at the rim, the relief slot below the bore of the slit types, and all loose screws.
