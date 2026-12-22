"""The drawing-free proof: what is committed and shown in the pull request. Every number from the full proof page, our own
section picture and SolidCraft's pictures of the part, and the command that regenerates the full page. No vendor imagery: the
page with the vendor's drawing stays on the reviewer's computer.

Writes <generator>/PROOF-<CODE>.md and <generator>/shots/proof-<code>-*.png (lint allows images only under shots/). One file per
proved code, so each profile of a generator keeps its own reviewed proof; rerunning a code replaces only that code's files."""
from __future__ import annotations
import html, re, shutil
from pathlib import Path
from . import page as pg, render, section as sec
from .compare import outline_rule, outline_failure, overlay_note, distance_text

def _f(v, nd=4):
    if v is None or v == "": return "-"
    if isinstance(v, str): return v.replace("|", "\\|")
    return f"{v:.{nd}f}".rstrip("0").rstrip(".") if abs(v) < 1e5 else f"{v:.0f}"

def _text(s: str) -> str:
    """The source citation without HTML: 'Catalog, page N (PDF)' -> 'Catalog, page N, <url>'."""
    m = re.search(r'href="([^"]+)"', s)
    t = html.unescape(re.sub(r"<[^>]+>", "", s)).replace(" (PDF)", "")
    return f"{t}: {m.group(1)}" if m else t

def section_png(props: dict, out_png: Path, W: int = 520) -> Path:
    pts = [q for lp in props["loops"] for q in sec.polyline(lp, 0.02)]
    u0, u1 = min(x for x, _ in pts), max(x for x, _ in pts); v0, v1 = min(y for _, y in pts), max(y for _, y in pts)
    m = 0.08 * max(u1 - u0, v1 - v0); u0 -= m; u1 += m; v0 -= m; v1 += m
    H = W * (v1 - v0) / (u1 - u0); sw = (u1 - u0) / 400
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{u0:.3f} {-v1:.3f} {u1 - u0:.3f} {v1 - v0:.3f}" width="{W}" height="{H:.0f}" '
           f'style="display:block;background:#fff"><path d="{pg._loops_d(props["loops"])}" fill="#d9dde2" fill-rule="evenodd" '
           f'stroke="#c0392b" stroke-width="{sw:.4f}"/></svg>')
    return render.svg_png(svg, out_png, W, int(round(H)))

def write(gen_dir: Path, proof_dir: Path, b: dict, props: dict, cmpd: dict | None, rows: list, indep: list, notes: list, meta: dict,
          command: str, views=()) -> Path:
    shots = gen_dir / "shots"; shots.mkdir(exist_ok=True)
    tag = "proof-" + re.sub(r"[^a-z0-9.]+", "-", b["code"].lower()).strip("-")
    for old in shots.glob(f"{tag}-*.png"):
        old.unlink()
    pics = [section_png(props, shots / f"{tag}-section.png").name]
    for v in views:
        svg, w, h = v.svg()
        pics.append(render.svg_png(svg, shots / f"{tag}-view-{v.name}.png", w, h).name)
    for s in b.get("shots", []):
        if (proof_dir / s).exists():
            dst = shots / f"{tag}-{s.removeprefix('shot-')}"; shutil.copyfile(proof_dir / s, dst); pics.append(dst.name)
    bad = []
    L = [f"# Proof: {b['code']}", "",
         f"Generator `{b['generator']}` {b['generator_version']}, {b['solidcraft']}; the part is made by "
         f"{b['inserted_by'].split(' (')[0]}, the way a user gets it.", "",
         f"Source: {_text(meta.get('source_html', ''))}.", "",
         "This file is the proof without the vendor's drawing. The full page, with the drawing, the overlay and the zoom, is made "
         "on your own computer from the public catalog (it is never committed or uploaded):", "",
         "```", command, "```", ""]
    dim = ["| Dimension (mm) | Tier | Printed | Drawing | Ours | Diff | Tol | Result | Note |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        d, ok = pg.evaluate(r)
        if ok is False: bad.append(r["item"])
        dim.append(f"| {_f(r['item'])} | {r.get('tier', '')} | {_f(r.get('printed'))} | {_f(r.get('drawing'), 3)} | {_f(r.get('ours'))} | "
                   f"{'' if d is None else f'{d:+.3f}'} | {_f(r.get('tol'), 3)} | {'' if ok is None else ('match' if ok else '**OUTSIDE**')} | "
                   f"{_f(r.get('note', ''))} |")
    ind = ["| Quantity | Published | Ours | Diff | Tolerance | Result | How |", "|---|---|---|---|---|---|---|"]; conflicts = []; wide = []
    for r in indep:
        pct, st = pg.indep_status(r)
        if st == "match" and pg.beyond_rounding(r):
            wide.append((r["item"], pct, r["rounding"])); st = f"match, beyond the printed rounding ±{r['rounding']:g}"
        if st in ("OUTSIDE", "STALE CONFLICT"): bad.append(r["item"])
        if st == pg.CONFLICT: conflicts.append(r["item"])
        how = r.get("how", "") + (f" DECLARED GAP: {r['gap']}" if r.get("gap") else "") + (f" SOURCE CONFLICT: {r['conflict']}" if r.get("conflict") else "")
        ind.append(f"| {_f(r['item'])} | {r['published']:g} | {_f(r['ours'], 3)} | {format(pct, "+.2f") + " %" if pct is not None else "-"} | ±{r['tol_pct']:.3g} % | "
                   f"{st if st.startswith('match') else '**' + st + '**'} | {_f(how)} |")
    spec = b["spec_rows"]; sfail = [r for r in spec if not r[0]]; sconf = [r for r in spec if r[0] == pg.CONFLICT]
    sgap = [r for r in spec if r[0] == pg.GAP]
    failure = outline_failure(cmpd, meta)
    if failure: bad.insert(0, failure)
    verdict = ("Everything checked matches within its stated tolerance." if not bad and not sfail
               else "NOT all matching: " + "; ".join(bad + [str(r[1]) for r in sfail]) + ".")
    verdict += " " + overlay_note(meta) if overlay_note(meta) else ""
    if conflicts or sconf:
        verdict = verdict.replace("Everything checked", "Everything else checked", 1)
        verdict += (" Declared source conflicts (the source's own printed values contradict each other; shown, not counted as matching): "
                    + "; ".join(str(x) for x in conflicts + [r[1] for r in sconf]) + ".")
    gaps = [r["item"] for r in indep if r.get("gap")] + [r[1] for r in spec if r[0] == pg.GAP]
    if gaps:
        verdict = verdict.replace("Everything checked", "Everything else checked", 1)
        verdict += " Declared gaps (shown, not counted as matching): " + "; ".join(gaps) + "."
    if wide and not bad and not sfail:
        verdict = verdict.replace("matches within its stated tolerance.", "is within its stated tolerance.", 1) + pg.verdict_beyond(wide)
    L += [f"**Verdict.** {verdict} Listed differences and gaps: {len(notes)}.", ""]
    if cmpd:
        L += ["## Outline against the drawing", "",
              distance_text(cmpd) + " " + (overlay_note(meta) or outline_rule(cmpd)), ""]
    L += ["## Dimension by dimension", "", *dim, "",
          "Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. "
          "Tier 3 = not shown: approximate or left out, marked.", "",
          "## Independent checks: published values the model was not built from", "", *ind, "",
          f"Section of the inserted part: area {props['area']:.3f} mm², Iu {props['Iu']:.1f} mm⁴, Iv {props['Iv']:.1f} mm⁴ "
          f"(exact integrals over {props['lines']} lines and {props['arcs']} arcs of the end face).", "",
          "## Differences and gaps (none hidden)", "", *[f"{i}. {n}" for i, n in enumerate(notes, 1)], "",
          f"## The generator's spec check on the inserted part ({len(spec) - len(sfail) - len(sconf) - len(sgap)} of {len(spec) - len(sconf) - len(sgap)} pass"
          f"{f', {len(sconf)} declared source conflicts' if sconf else ''}{f', {len(sgap)} declared gaps' if sgap else ''})", "",
          "| | Check | Spec | Got | Tol | Source |", "|---|---|---|---|---|---|",
          *[f"| {pg.spec_label(r[0])} | " + " | ".join(_f(str(c)) for c in r[1:6]) + " |" for r in spec], "",
          "## Pictures (ours only)", "",
          *[f"![{p}](shots/{p})" for p in pics], "",
          f"`{pics[0]}`: the end face of the inserted part from its exact edges. "
          + ("`view-*`: the catalog page's views from the measured faces and edges, with every printed letter. " if views else "")
          + "The others: SolidCraft's own renderer.", ""]
    from runtime.proof import folder
    p = gen_dir / f"PROOF-{folder(b['code'])}.md"; p.write_text("\n".join(L)); return p
