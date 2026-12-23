"""The proof page: one self-contained HTML file a maintainer reads in two minutes. It shows the vendor's drawing, so it stays in
the local proof folder: never commit it, never publish it."""
from __future__ import annotations
import base64, html, math
from pathlib import Path
from . import drawing as dr, section as sec, render
from .compare import outline_rule, outline_failure, overlay_note, distance_text

from .status import CONFLICT, GAP, indep_status, spec_label, beyond_rounding, verdict_beyond   # pure helpers (no PDF libraries), shared with public.py and the tests

def _b64(p: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()

def _fmt(v, nd=4):
    if v is None: return "-"
    if isinstance(v, str): return html.escape(v)
    return f"{v:.{nd}f}".rstrip("0").rstrip(".") if abs(v) < 1e5 else f"{v:.0f}"

def _path_d(segments):
    out = []
    for k, p in segments:
        if k == "l": out.append(f"M{p[0][0]:.4f},{-p[0][1]:.4f}L{p[1][0]:.4f},{-p[1][1]:.4f}")
        else: out.append(f"M{p[0][0]:.4f},{-p[0][1]:.4f}C" + " ".join(f"{x:.4f},{-y:.4f}" for x, y in p[1:]))
    return "".join(out)

def _loops_d(loops):
    d = ""
    for lp in loops:
        pts = sec.polyline(lp, 0.02)
        d += "M" + "L".join(f"{x:.4f},{-y:.4f}" for x, y in pts) + "Z"
    return d

def evaluate(row):
    """A dimension row: compare ours with the printed value (tier 1), else with the drawing (tier 2). -> (diff, ok or None)."""
    ref = row.get("printed") if isinstance(row.get("printed"), (int, float)) else row.get("drawing")
    if not isinstance(ref, (int, float)) or not isinstance(row.get("ours"), (int, float)): return None, None
    d = row["ours"] - ref
    return d, abs(d) <= row.get("tol", 0.005) + 1e-12

def write(out: Path, b: dict, props: dict, drw: dict | None, cmpd: dict | None, rows: list, indep: list, notes: list,
          meta: dict, raster: Path | None, shots: list[str], zoom=None, views=()) -> Path:
    W = 560
    parts = []
    svg_side = svg_over = svg_zoom = ""
    def panel(name, inner, viewbox, w, h, caption):
        """A figure as an inline PNG (rendered with Chromium); inline SVG only when no Chromium is found."""
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox}" width="{w}" height="{h:.0f}" style="display:block;background:#fff">{inner}</svg>'
        try:
            img = render.svg_png(svg, out / f"fig-{name}.png", w, int(round(h)))
            body = f'<img src="{_b64(img)}" width="{w}" height="{h:.0f}" style="border:1px solid #ccc">'
        except RuntimeError as ex:
            body = f'<div style="border:1px solid #ccc">{svg}</div>'; caption += f" (inline SVG: {html.escape(str(ex))})"
        return f"<figure>{body}<figcaption>{caption}</figcaption></figure>"
    if drw:
        (ua, va), (ub, vb_) = drw["clip_mm"]
        u0, u1 = sorted((ua, ub)); v0, v1 = sorted((va, vb_))      # the clip's corners, in either order
        # one frame for every panel: the profile's box plus the same margin on each side (room for the dimension lettering),
        # inside the clip, so source, ours and overlay line up exactly
        pts = [q for lp in props["loops"] for q in sec.polyline(lp, 0.05)]
        bu0, bu1 = min(x for x, _ in pts), max(x for x, _ in pts); bv0, bv1 = min(y for _, y in pts), max(y for _, y in pts)
        m = min(0.55 * max(bu1 - bu0, bv1 - bv0), bu0 - u0, u1 - bu1, bv0 - v0, v1 - bv1)   # same margin on all four sides
        m = max(m, 0.0)
        cu0, cu1, cv0, cv1 = u0, u1, v0, v1                          # the clip the raster covers
        u0, u1, v0, v1 = max(u0, bu0 - m), min(u1, bu1 + m), max(v0, bv0 - m), min(v1, bv1 + m)
        vb = f"{u0:.3f} {-v1:.3f} {u1 - u0:.3f} {v1 - v0:.3f}"; H = W * (v1 - v0) / (u1 - u0)
        if raster:
            if drw.get("raster_transform"):
                # The generator mapped the drawing's axes onto the section's (an axis swap or turn): place the page in its
                # own frame (raster_clip_mm) and map it with the same affine map, given as an SVG matrix(a b c d e f).
                (ra, rva), (rb, rvb) = drw["raster_clip_mm"]
                r0, r1 = sorted((ra, rb)); s0, s1 = sorted((rva, rvb))
                mtx = " ".join(f"{x:.6f}" for x in drw["raster_transform"])
                back = (f'<image href="{_b64(raster)}" x="{r0:.4f}" y="{-s1:.4f}" width="{r1 - r0:.4f}" height="{s1 - s0:.4f}" '
                        f'preserveAspectRatio="none" transform="matrix({mtx})"/>')
            else:
                back = f'<image href="{_b64(raster)}" x="{cu0:.4f}" y="{-cv1:.4f}" width="{cu1 - cu0:.4f}" height="{cv1 - cv0:.4f}" preserveAspectRatio="none"/>'
            back_note = "the vendor's page as it prints (lettering included)"
            src_fig = panel("source", back, vb, W, H, f"Source: {back_note}.")
        else:
            back = "".join(f'<path d="{_path_d(segs)}" fill="{"#0002" if op == "fill" else "none"}" stroke="#222" stroke-width="{max(w, 0.05):.3f}"/>'
                           for op, w, segs in drw["all_paths_mm"])
            back_note = "the vendor's drawing redrawn from its vector paths (no lettering: pip install pypdfium2 to render the page)"
            src_fig = panel("source", back, vb, W, H, f"Source: {back_note}.")
        ours_fill = f'<path d="{_loops_d(props["loops"])}" fill="#d9dde2" fill-rule="evenodd" stroke="#c0392b" stroke-width="{drw["stroke_mm"]/2:.3f}"/>'
        svg_side = src_fig + panel("ours", ours_fill, vb, W, H, "Ours: the section face of the inserted part from its exact edges, same scale and place.")
        ours_line = f'<path d="{_loops_d(props["loops"])}" fill="none" stroke="#e01e1e" stroke-width="{drw["stroke_mm"]/3:.3f}"/>'
        svg_over = panel("overlay", back + ours_line, vb, W, H, "Overlay: ours in red on the source.")
        if zoom:
            z0, zv0, z1, zv1 = zoom
            cat = f'<path d="{_path_d(drw["segments"])}" fill="none" stroke="#111" stroke-opacity="0.35" stroke-width="{drw["stroke_mm"]:.3f}"/>'
            ol = f'<path d="{_loops_d(props["loops"])}" fill="none" stroke="#e01e1e" stroke-width="{(z1 - z0) / 400:.4f}"/>'
            svg_zoom = panel("zoom", cat + ol, f"{z0} {-zv1} {z1 - z0} {zv1 - zv0}", W, W * (zv1 - zv0) / (z1 - z0),
                             f"Zoom, mm: gray = the source outline at its real line width ({drw['stroke_mm']:.2f} mm), red = ours.")
    views_html = ""
    for v in views:
        svg, w, h = v.svg(W)
        try:
            ours = f'<img src="{_b64(render.svg_png(svg, out / f"fig-view-{v.name}.png", w, h))}" width="{w}" height="{h}" style="border:1px solid #ccc">'
        except RuntimeError as ex:
            ours = f'<div style="border:1px solid #ccc">{svg}</div><!-- inline SVG: {html.escape(str(ex))} -->'
        src = (f'<figure><img src="{_b64(out / v.source)}" style="border:1px solid #ccc"><figcaption>Source: the same view on the vendor\'s page.'
               '</figcaption></figure>') if v.source else ""
        views_html += f'<div class="row">{src}<figure>{ours}<figcaption>Ours: {html.escape(v.caption)}</figcaption></figure></div>'
    if views_html:
        views_html = ("<h2>2a. The catalog page's views of ours, with every printed letter</h2><p>Drawn from the measured faces and edges of the inserted "
                      "part. Each line ends at the feature it ends at on the page; its value is the distance measured there, compared in section 3.</p>" + views_html)
    dim_html = ""; bad = []
    for r in rows:
        d, ok = evaluate(r)
        cls = "warn" if ok is False or r.get("difference") else ("dep" if r.get("not_independent") else "")
        if ok is False: bad.append(r["item"])
        dim_html += (f'<tr class="{cls}"><td>{html.escape(r["item"])}</td><td>{r.get("tier", "")}</td><td>{_fmt(r.get("printed"))}</td>'
                     f'<td>{_fmt(r.get("drawing"), 3)}</td><td>{_fmt(r.get("ours"))}</td><td>{_fmt(r.get("measured"))}</td>'
                     f'<td>{"" if d is None else f"{d:+.3f}"}</td><td>{_fmt(r.get("tol"), 3)}</td>'
                     f'<td>{"" if ok is None else ("match" if ok else "OUTSIDE")}</td><td>{html.escape(r.get("note", ""))}</td></tr>')
    ind_html = ""; conflicts = []; wide = []
    for r in indep:
        pct, st = indep_status(r)
        if st == "match" and beyond_rounding(r):
            wide.append((r["item"], pct, r["rounding"])); st = f"match, beyond the printed rounding ±{r['rounding']:g}"
        if st in ("OUTSIDE", "STALE CONFLICT"): bad.append(r["item"])
        if st == CONFLICT: conflicts.append(r["item"])
        how = r.get("how", "") + (f" DECLARED GAP: {r['gap']}" if r.get("gap") else "") + (f" SOURCE CONFLICT: {r['conflict']}" if r.get("conflict") else "")
        ind_html += (f'<tr class="{"" if st.startswith("match") else "warn"}"><td>{html.escape(r["item"])}</td><td>{r["published"]:g}</td><td>{_fmt(r["ours"], 3)}</td>'
                     f'<td>{format(pct, "+.2f") + " %" if pct is not None else "-"}</td><td>&plusmn;{r["tol_pct"]:.3g} %</td><td>{st}</td><td>{html.escape(how)}</td></tr>')
    spec = b["spec_rows"]; sfail = [r for r in spec if not r[0]]; sconf = [r for r in spec if r[0] == CONFLICT]
    sgap = [r for r in spec if r[0] == GAP]
    spec_html = "".join(f'<tr class="{"" if r[0] is True else "warn"}"><td>{spec_label(r[0])}</td>' + "".join(f"<td>{html.escape(str(c))}</td>" for c in r[1:6]) + "</tr>" for r in spec)
    dist = ""
    if cmpd:
        dist = "<p>" + html.escape(distance_text(cmpd) + " " + (overlay_note(meta) or outline_rule(cmpd))) + "</p>"
        failure = outline_failure(cmpd, meta)
        if failure: bad.insert(0, failure)
    notes_html = "".join(f"<li>{html.escape(n)}</li>" for n in notes) or "<li>None.</li>"
    verdict = ("Everything checked matches within its stated tolerance." if not bad and not sfail else
               "NOT all matching: " + "; ".join(html.escape(x) for x in bad + [r[1] for r in sfail]) + ".")
    verdict += " " + html.escape(overlay_note(meta)) if overlay_note(meta) else ""
    if conflicts or sconf:
        verdict = verdict.replace("Everything checked", "Everything else checked", 1)
        verdict += (" Declared source conflicts (the source's own printed values contradict each other; shown, not counted as matching): "
                    + "; ".join(html.escape(str(x)) for x in conflicts + [r[1] for r in sconf]) + ".")
    gaps = [r["item"] for r in indep if r.get("gap")] + [r[1] for r in spec if r[0] == GAP]
    if gaps:
        verdict = verdict.replace("Everything checked", "Everything else checked", 1)
        verdict += " Declared gaps (shown, not counted as matching): " + "; ".join(html.escape(str(x)) for x in gaps) + "."
    if wide and not bad and not sfail:
        verdict = verdict.replace("matches within its stated tolerance.", "is within its stated tolerance.", 1) + html.escape(verdict_beyond(wide))
    shots_html = "".join(f'<img class="shot" src="{_b64(out / s)}">' for s in shots)
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Proof: {html.escape(b["code"])}</title><style>
body{{font:15px/1.45 system-ui,sans-serif;max-width:1180px;margin:24px auto;padding:0 16px;color:#1b1f24}} h1{{font-size:24px;margin:0 0 4px}}
h2{{font-size:19px;margin:30px 0 8px;border-bottom:1px solid #ddd;padding-bottom:4px}} table{{border-collapse:collapse;width:100%;font-size:13.5px}}
td,th{{border:1px solid #d6d9dd;padding:4px 7px;text-align:left;vertical-align:top}} th{{background:#f2f4f6}} tr.warn td{{background:#fff3cd}}
tr.dep td{{background:#eef2f7}} .verdict{{border:1px solid #9ccc9c;background:#e8f5e9;padding:10px 14px;border-radius:6px}} .verdict.bad{{border-color:#e0a800;background:#fff3cd}}
.row{{display:flex;gap:18px;flex-wrap:wrap}} figure{{margin:0}} figcaption{{font-size:13px;color:#555;max-width:{W}px}} img.shot{{width:100%;border:1px solid #ccc;margin-top:8px}}
code{{background:#f2f4f6;padding:0 3px}} figure,tr,.verdict{{break-inside:avoid}} img.shot{{break-inside:avoid}}
.row{{flex-wrap:nowrap}} .row figure{{flex:1 1 0;min-width:0}} .row figure img{{width:100%;height:auto}}
@media print{{
@page{{size:A4;margin:12mm}}
body{{margin:0;max-width:none;font-size:12px}}
h2{{margin-top:16px;break-after:avoid-page}}
.row{{break-inside:avoid-page}}
figure{{break-inside:avoid-page}} figcaption{{break-before:avoid-page}}
figure img,.row figure img,figure svg{{display:block;width:100%;height:auto;max-height:85mm;object-fit:contain}}
img.shot{{width:auto;max-width:100%;height:auto;max-height:150mm;object-fit:contain}}
table,tbody{{break-inside:auto}} thead{{display:table-header-group}} tr{{break-inside:avoid-page}}
th,td{{padding:1px 5px;font-size:10px;line-height:1.3}}
}}</style></head><body>
<h1>Proof: {html.escape(b["code"])}</h1>
<p>Generator <code>{b["generator"]}</code> {b["generator_version"]}, {html.escape(b["solidcraft"])}; inserted by {html.escape(b["inserted_by"].split(" (")[0])}.
Source: {meta.get("source_html", "")}. This page shows the vendor's drawing for review only: it stays on this computer and is never committed or published.</p>
<div class="verdict{'' if not bad and not sfail and not conflicts and not sconf and not gaps else ' bad'}"><b>Verdict.</b> {verdict} Listed differences and gaps: {len(notes)} (section 6).</div>
<h2>1. Source drawing next to ours, same scale</h2><div class="row">{svg_side}</div>
<h2>2. Overlay</h2><div class="row">{svg_over}{svg_zoom}</div>{dist}{views_html}
<h2>3. Dimension by dimension</h2>
<table><thead><tr><th>Dimension (mm)</th><th>Tier</th><th>Printed</th><th>Drawing, measured from its vectors</th><th>Ours, exact geometry</th><th>Ours, SolidCraft measure</th><th>Diff</th><th>Tol</th><th>Result</th><th>Note</th></tr></thead><tbody>{dim_html}</tbody></table>
<p>Tier 1 = printed: must match. Tier 2 = drawn, not dimensioned: measured from the drawing and marked so in the part. Tier 3 = not shown: approximate or left out, marked. Blue rows were read from this same drawing when the generator was written: agreeing again only shows they were carried over correctly.</p>
<h2>4. Independent checks: values the source publishes that the model was not built from</h2>
<table><thead><tr><th>Quantity</th><th>Published</th><th>Ours</th><th>Diff</th><th>Tolerance</th><th>Result</th><th>How</th></tr></thead><tbody>{ind_html}</tbody></table>
<p>Section of the built part: area {props["area"]:.3f} mm2, Iu {props["Iu"]:.1f} mm4, Iv {props["Iv"]:.1f} mm4, Zu {props["Zu"]:.1f} mm3, Zv {props["Zv"]:.1f} mm3
(exact integrals over {props["lines"]} lines and {props["arcs"]} arcs, about the centroid ({props["centroid"][0]:.2e}, {props["centroid"][1]:.2e})).</p>
<h2>5. The part in SolidCraft</h2>{shots_html}
<h2>6. Differences and gaps (none hidden)</h2><ol>{notes_html}</ol>
<h2>7. The generator's own spec check on the inserted part ({len(spec) - len(sfail) - len(sconf) - len(sgap)} of {len(spec) - len(sconf) - len(sgap)} pass{f', {len(sconf)} declared source conflicts' if sconf else ''}{f', {len(sgap)} declared gaps' if sgap else ''})</h2>
<table><thead><tr><th></th><th>Check</th><th>Spec</th><th>Got</th><th>Tol</th><th>Source</th></tr></thead><tbody>{spec_html}</tbody></table>
<p style="color:#666;font-size:13px">Made by <code>tools/proof</code>. Section properties: Green's theorem over the face's loops; each arc is fixed by the
start, middle and end point SolidCraft reports, and its length is checked against SolidCraft's. Drawing: the vendor PDF's own vector
paths, scaled so the outline has the printed overall size{f' ({drw["pt_per_mm"]:.4f} pt/mm, x/y scale ratio {drw["scale_x_vs_y"]:.5f})' if drw else ''}.</p>
</body></html>"""
    p = out / "index.html"; p.write_text(page); return p
