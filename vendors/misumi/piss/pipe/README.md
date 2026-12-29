# MISUMI pipes

`misumi.piss.pipe` 0.2.0: steel pipes with a chosen bore and stainless steel pipes with a chosen wall, cut to length. Source: MISUMI FA catalog 2019 US,
p.2497. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

- `<type><D>-<V>-<L>` for PISS (1050 steel), PISK (black oxide) and PISN (electroless nickel plating): `PISS20-10-400`. `-LKC` at the end asks for the
  tighter length tolerance, for L 100 to 500; the shape is the same.
- `-MC` taps one end of a PISS, PISK or PISN pipe, drawn at the left (the page says only "one end"); `-WMC` taps both ends. The D/V alteration cell fixes the metric coarse thread and its depth of 2M. For example, `PISS20-8-400-MC` has a left M10 thread 20 mm deep. Do not append a thread number.
- `PIPS<D>-<t>-<L>` for 304 stainless steel drawn pipe: `PIPS4-1-125`.

L is in 1 mm steps. Each D takes the bores or walls printed for it. A code that is not offered is refused with the reason, in the same words from
SolidCraft and from the checker.

## What is modeled

One body along the X axis, the left end at x = 0.

- **Printed and checked:** L, D, V or t, and the chamfer C on the outside edge of both ends of PIPS. D and V of PISS, PISK and PISN are drawn at the
  middle of their printed limits (D -0.1/-0.2, V +0.1/+0.3); PIPS is drawn at its nominal size. The checker also names each tapped end and measures its thread designation, axial position and 2M depth.
- **Left out:** the edges of PISS, PISK and PISN, for which the page prints only "C0.5 or less".
- **Not printed in the catalog:** the tap drill of a tapped end and the shoulder behind the thread. The page gives only the thread size and its
  depth. Both are drawn as appearance and shown as GAP: usual coarse tap drills, with a flat annular shoulder at the printed thread end where enlarged. M5 on V4 and M12 on V10 already have the drill diameter at the modeled V midpoint, so their through bore is not enlarged. Drill diameters, mouth and shoulder counts, bore-end positions, flat shoulder planes, and the exact volume depending on them are GAP, never checked. The volume must still lie between the untapped pipe and the same pipe with M bored out over the printed depth. Untapped pipes retain their full outline and volume checks. No dimensions are scaled.
- **Refused:** blank or dashed tap cells, PIPS alterations, thread-number suffixes and combinations of alterations. D25/V6 is printed in the alteration table but absent from all three size tables, so it remains refused. MC requires L > 2M and WMC L > 4M; unlike the rod page, this page gives no rule for through threads when the regions meet. The base range is 10–1000 mm in 1 mm steps. PIPS with t 0.5 remains refused because C0.5 leaves no end face.
