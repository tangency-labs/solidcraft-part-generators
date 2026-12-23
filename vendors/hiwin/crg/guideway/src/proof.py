"""End-view overlays: the model's end section against the printed end view.

The catalog draws one schematic end view per table and reuses it for every
size, so the overlay has its own scale per axis, each taken from a printed
dimension. A block code leaves the rail out of the drawing and a rail code
keeps only the rail, so like is compared with like.
"""
from .guideway import parse, BLOCKS, CENTER_HOLES, RAILS, PROTECTION_LENGTHS

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
SIZES = ('15', '20', '25', '30', '35', '45', '55', '65')
# family: (printed page, clip in page points). tools/proof strokes: outline .5 pt.
VIEWS = {'CRGH': (183, [109, 325, 186, 387]),
         'CRGL': (184, [102, 328, 178, 381]),
         'CRGW': (185, [121, 327, 226, 380])}
# PDF page index (from zero) is the printed page plus two.
DRAWINGS = {(family, size): dict(url=URL, page=page + 2, clip=clip, stroke_pt=.5,
                                 printed_page=page)
            for family, (page, clip) in VIEWS.items() for size in SIZES}


def comparison_kind(code):
    """runtime.proof.build reads the first body: Block 1 or Rail."""
    return 'block' if parse(code).kind == 'block' else 'rail'


def drawing(code):
    part = parse(code)
    family = part.model[:4] if part.model else 'CRGH'
    view = dict(DRAWINGS[family, part.size])
    rail = RAILS[part.size]
    if part.kind != 'block':
        height = float(rail['HR'])
        width = float(rail['WR'])
        at = 0.0
    else:
        spec = BLOCKS[part.model]
        width, height = float(spec['W']), float(spec['H'])
        at = section_x(part, spec)
    # Drawing WR/W ratios: H .485714, L .485713, W .340007.
    # Only size 35 matches: 34/70 (H/L), 34/100 (W). HR/H agrees
    # within 0.7% (H/L) and 0.001% (W); see the catalog end views.
    borrowed = (dict(vendor='HIWIN', drawn=family + '35',
                     requested=family + part.size, page=view['printed_page'])
                if part.size != '35' else None)
    return dict(view, borrowed_drawing=borrowed, size_mm=(width, height), origin_mm=(0, height/2), plane='x', at=at,
                pad=.1, source_html=f"HIWIN 2024 printed p.{view['printed_page']}")


def section_x(part, spec):
    """End face of the first block body, whose edges the proof runner reads.

    model.edges reports existing edges; it does not slice an interior plane.
    Assemblies use the rail (the first body), so this is for standalone blocks.
    """
    length = float(PROTECTION_LENGTHS['CRG' + part.size + part.model[-2], part.protection]['L'])
    return (length - float(spec['L1']))/2


def inside(path, clip):
    x0, y0, x1, y1 = clip
    return all(x0 <= q[0] <= x1 and y0 <= q[1] <= y1 for item in path['items'] for q in item[1:])


def rail_chain(paths, tol=.05):
    """Indices of the strokes joined end to end with the lowest stroke: the
    rail outline. The block is drawn as separate chains."""
    ends = [[item[i] for item in path['items'] for i in (1, -1)] for path in paths]
    lowest = max(range(len(paths)), key=lambda i: max(q[1] for q in ends[i]))
    chain, pending = {lowest}, [lowest]
    while pending:
        here = pending.pop()
        for other in range(len(paths)):
            if other not in chain and any(abs(a[0] - b[0]) <= tol and abs(a[1] - b[1]) <= tol
                                          for a in ends[here] for b in ends[other]):
                chain.add(other)
                pending.append(other)
    return chain


def select(paths, kind, spec):
    """The outline strokes that belong to the compared part."""
    outline = [p for p in paths if p['op'] in ('stroke', 'fillstroke')
               and abs(p['width'] - spec['stroke_pt']) <= .01 and inside(p, spec['clip'])]
    if not outline:
        raise ValueError('no outline strokes in the catalog clip')
    if kind == 'assembly':
        return outline
    chain = rail_chain(outline)
    return [p for i, p in enumerate(outline) if (i in chain) == (kind == 'rail')]


def frame(paths, kind, spec):
    """pt-to-mm map of the view, one scale per axis from printed dimensions."""
    chosen = select(paths, 'rail' if kind == 'rail' else 'assembly', spec)
    points = [q for p in chosen for item in p['items'] for q in item[1:]]
    x0, x1 = min(q[0] for q in points), max(q[0] for q in points)
    y0, y1 = min(q[1] for q in points), max(q[1] for q in points)
    width, height = spec['size_mm']
    sx, sy = (x1 - x0)/width, (y1 - y0)/height
    cx, cy = (x0 + x1)/2, (y0 + y1)/2
    ox, oy = spec['origin_mm']
    # The catalog looks from the grease nipple end (-X), a section on an X plane
    # from +X: the drawing's left is +Y, so it is mirrored into the section's frame.
    return sx, sy, (cx, cy), lambda q: (-(q[0] - cx)/sx + ox, -(q[1] - cy)/sy + oy)


def outline(code, pdf, spec):
    from runtime.proof.pdfvec import page_paths
    kind = comparison_kind(code)
    paths = page_paths(str(pdf), spec['page'])
    sx, sy, centre, to_mm = frame(paths, kind, spec)
    mean = (sx + sy)/2

    def segments(items):
        return [[item[0], [to_mm(q) for q in item[1:]]] for item in items]
    clip = spec['clip']
    mapped = [to_mm((clip[2], clip[3])), to_mm((clip[0], clip[1]))]
    # The page raster sits in the frame of a single mean scale; the matrix
    # stretches it to the two printed scales (SVG coordinates are x, -y).
    ax, ay = mean/sx, mean/sy
    ox, oy = spec['origin_mm']
    raster = [(((clip[0] - centre[0])/mean) + ox, (-(clip[3] - centre[1])/mean) + oy),
              (((clip[2] - centre[0])/mean) + ox, (-(clip[1] - centre[1])/mean) + oy)]
    return {'fill': False, 'pt_per_mm': mean, 'scale_x_vs_y': sx/sy,
            'stroke_mm': spec['stroke_pt']/mean, 'centre_pt': list(centre),
            'origin_mm': list(spec['origin_mm']),
            'segments': [s for p in select(paths, kind, spec) for s in segments(p['items'])],
            'all_paths_mm': [[p['op'], p['width']/mean, segments(p['items'])]
                             for p in paths if inside(p, clip)],
            'clip_mm': mapped, 'raster_clip_mm': raster,
            'raster_transform': [-ax, 0, 0, ay, ox*(1 + ax), -oy*(1 - ay)],
            'uncertainty_x': spec['stroke_pt']/2/sx, 'uncertainty_y': spec['stroke_pt']/2/sy}


def dimensions(code, props, drw):
    part = parse(code)
    u0, u1, v0, v1 = props['bbox']
    # Section coordinates on an X plane are global Y and Z; Z = 0 is the rail base.
    if part.kind != 'block':
        rail = RAILS[part.size]
        values = [('WR', rail['WR'], u1 - u0),
                  ('HR', rail['HR'], v1 - v0)]
    else:
        spec = BLOCKS[part.model]
        values = [('W', spec['W'], u1 - u0), ('H', spec['H'], v1)]
        if part.kind == 'block':
            values.append(('H1', spec['H1'], v0))
    return [dict(item=label, tier=1, printed=float(printed), drawing=None, ours=actual,
                 tol=.005, note='printed table value') for label, printed, actual in values]


def assembly_sections(code, rail_edges, block_edges):
    """Project two existing end faces to Y/Z, without inventing a cut face."""
    from runtime.proof.section import properties
    part = parse(code)
    if part.kind != 'assembly':
        raise ValueError('assembly end projection requires a rail with blocks')
    spec = BLOCKS[part.model]
    length = float(PROTECTION_LENGTHS['CRG' + part.size + part.model[-2], part.protection]['L'])
    gap = float(spec['G']) + 5  # Appearance spacing, as declared by the reader.
    used = part.count*length + (part.count - 1)*gap
    block_at = (part.length - used)/2 + section_x(part, spec)
    rail = properties(rail_edges, 'x', 0)
    block = properties(block_edges, 'x', block_at)
    return rail, block


def write_assembly_overlay(code, build, pdf, out):
    """Local drawing-bearing artifact; never copied to a public proof."""
    import json
    from pathlib import Path
    from runtime.check import run_measure
    from runtime.proof.page import _path_d, _loops_d
    from runtime.proof.compare import outline_distance
    part = parse(code)
    if part.kind != 'assembly':
        raise ValueError('assembly overlay requires a rail with blocks')
    edges = run_measure(build['host'], [
        {'command': 'model.edges', 'params': {'body': name}}
        for name in ('Rail', 'Block 1')], str(out), 'assembly-end-edges')
    rail, block = assembly_sections(code, *edges)
    row = BLOCKS[part.model]
    height, width = float(row['H']), float(row['W'])
    view = dict(DRAWINGS[part.model[:4], part.size],
                size_mm=(width, height), origin_mm=(0, height/2))
    # outline() normally follows the first body. Request both drawing chains
    # explicitly here: this projection includes both measured bodies.
    from runtime.proof.pdfvec import page_paths
    paths = page_paths(str(pdf), view['page'])
    sx, sy, _, to_mm = frame(paths, 'assembly', view)
    drawing = {'fill': False, 'stroke_mm': view['stroke_pt']/min(sx, sy),
               'segments': [[item[0], [to_mm(q) for q in item[1:]]]
                            for path in select(paths, 'assembly', view) for item in path['items']]}
    combined = {'loops': rail['loops'] + block['loops']}
    distance = outline_distance(drawing, combined)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-width/2-2} {-height-2} {width+4} {height+4}">'
           '<title>Assembly end projection: catalog red, measured rail and block blue</title>'
           f'<path d="{_path_d(drawing["segments"])}" fill="none" stroke="red" stroke-width="{drawing["stroke_mm"]}"/>'
           f'<path d="{_loops_d(combined["loops"])}" fill="none" stroke="blue" stroke-width="0.12"/></svg>')
    out = Path(out)
    (out/'assembly-end.svg').write_text(svg)
    (out/'assembly-end.json').write_text(json.dumps({
        'code': code, 'printed_page': view['printed_page'],
        'scale_x_vs_y': sx/sy, 'uncertainty_x': view['stroke_pt']/2/sx,
        'uncertainty_y': view['stroke_pt']/2/sy, 'comparison': distance,
        'rail_plane': rail['plane'], 'block_plane': block['plane'],
        'note': 'End projection of separate existing faces, not a common section. '
                'Caps, seals, cover strip and grease fitting excluded. No mass claim.'}, indent=2))


def independent(code, props, build):
    if parse(code).kind == 'assembly':
        from pathlib import Path
        from runtime.proof.drawing import fetch
        out = Path(build['host']).parent
        if not Path(build['host']).is_file():
            # tools/proof --skip-build on replies from CI: there is no inserted design to measure for the local overlay.
            print('assembly end overlay skipped: no inserted design', build['host'])
            return []
        # tools/proof has already fetched this catalog into its shared cache.
        from runtime.registry import ROOT
        cache = ROOT/'.proof'/'sources'
        pdf = fetch(URL, cache)
        write_assembly_overlay(code, build, pdf, out)
    return []


def notes(code, props, drw):
    part = parse(code)
    lines = ['The end view is one schematic shared by every size of its table: it shows the '
             'front face, with screws, grease fitting and hidden lines that the body end face does not have.']
    if part.model and part.model.startswith('CRGW'):
        lines.append('Below T, the size-35 drawing shows a 0.500 mm left side inset and a flush right wall. '
                     'The model uses the drawn left inset (0.005 W) and a flush right wall. '
                     'Printed W and T remain exact.')
    elif part.kind == 'block':
        lines.append('Only the left side wall steps in; the right wall is drawn flush with W/2 down to the bottom chamfer, '
                     'and the model follows the drawing.')
    if part.kind != 'rail' and CENTER_HOLES.get(part.model, {}).get('pocket_diameter'):
        lines.append('The center-row thread depth (7.8 mm) and the pocket below it (diameter 14 mm) are measured from the '
                     'hidden lines on p.185; they are not printed dimensions.')
    elif part.kind != 'rail' and part.model in CENTER_HOLES:
        lines.append(f"The center-row thread depth ({CENTER_HOLES[part.model]['thread_depth']} mm) is scaled from the p.185 view, "
                     'which is drawn for size 35; it may differ from the real block.')
    if part.size == '35':
        if part.kind != 'block':
            lines.append('The drawn rail base has local 0.497 mm steps above Z=0; printed HR remains exact. '
                         'The steel base flats are modeled from the registered drawing.')
        elif part.model.startswith('CRGH'):
            lines.append('The central top vector is Z=54.500 mm while shoulders reach printed H=55 mm. '
                         'The two local top flats are modeled as drawn-only steel reliefs.')
        elif part.model.startswith('CRGL'):
            lines.append('The left side vector is Y=-34.499 mm inside the printed 70 mm width. '
                         'The left shoulder relief is modeled from the registered drawing.')
    ratio = drw.get('scale_x_vs_y')
    if ratio is not None:
        lines.append(f'Drawing x/y scale ratio {ratio:.4f} (1 is to scale). Each axis is scaled by its '
                     f"own printed dimension; half-stroke reading uncertainty X ±{drw['uncertainty_x']:.3f} mm, "
                     f"Y ±{drw['uncertainty_y']:.3f} mm.")
    if part.model and part.model.startswith('CRGW'):
        lines.append('The channel roof includes the p.185 drawn-only rise of 0.6 mm at size 35, scaled with HR for other sizes. The two drawn top flats are 0.5 mm deep at size 35, scaled with H.')
    lines.append('The rail raceway profile and the channel around it are drawn-only, read from the p.183 '
                 'end view (data/profile.csv). No value is back-solved and none is tuned.')
    if part.kind == 'assembly':
        lines.append('This overlay compares only the rail end face, the first body read by the proof runner. '
                     'The supplementary local assembly-end.svg projects the measured rail and first block end faces; '
                     'assembly-end.json records the distance and axis scales. Caps, seals and cover strip are excluded.')
    elif part.kind == 'rail' and part.cover:
        lines.append('The overlay compares the steel rail only; HC is checked from the separate cover-strip body by the spec checker.')
    lines.append('The maximum-L projections and end-seal outlines are appearance approximations; '
                 'the spec checker measures only their printed axial dimensions. Scrapers and second seals have printed axial thicknesses and approximate lateral outlines.')
    lines.append('Block and rail masses are declared gaps: the catalog states no density.')
    if part.kind != 'block':
        lines.append('No rail-only end view is printed: the rail outline is taken out of the assembly view.')
    return lines
