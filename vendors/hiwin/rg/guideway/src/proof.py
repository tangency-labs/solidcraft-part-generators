"""Diagnostic end-view comparisons, with unmodeled detail declared explicitly."""
from .catalogue import parse, SIZES

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# The catalog prints one end view per table. Both are drawn to scale as size 35:
# W, H, H1, B, WR and HR of size 35 all give the same points per millimeter
# (p.166: 1.0235, p.168: 0.9428). T and T1 are not to scale. Other sizes borrow it.
# Clips and outline widths checked against the supplied single-page vector PDFs
# using tools/proof strokes; public PDF index = printed page + 2 (zero based).
DRAWINGS = {
    (series, size): dict(url=URL, page=page+2, clip=clip, stroke_pt=.5)
    for series, page, clip in [('RGH', 166, [96, 335, 170, 393]),
                               ('RGW', 168, [105, 340, 201, 387])]
    for size in SIZES
}


DRAWN_SIZE = '35'
# Path ordinals in the cited full PDF, printed p.166: the rail's own outline,
# from the base (771-781) over the side faces (528, 554), notches, flanks and
# waist (518-549, 734-749) to the top line (570). Not the block end seal, whose
# two lines run outside it (511-569 and 715-729), and not the hidden lines of
# the mounting hole (783-787).
RAIL_PATHS = ({518, 520, 521, 522, 524, 526, 528, 530, 539, 540, 541, 542, 544,
               545, 546, 547, 549, 551, 554, 555, 570}
              | set(range(734, 750)) | set(range(771, 782)))
BLOCK_PATHS = {
    'RGH': {511, 513, 514, 515, 517, 519, 523, 525, 527, 529, 531,
            532, 534, 535, 536, 537, 538, 543, 548, 550, 552, 553,
            556, 557, 558, 560, 561, 563, 565, 566, 567, 569},
    'RGW': {48, 49, 51, 52, 53, 55, 57, 60, 63, 65, 67, 70, 71,
            72, 77, 81, 83, 84, 85, 86, 87, 91, 92, 94, 95, 96,
            99, 100, 101, 89, 311, 312},
}


def selected_paths(paths, code):
    """Only the exterior and channel; exclude nipples, hidden and dimension lines."""
    p = parse(code)
    ids = RAIL_PATHS if p.kind != 'block' else BLOCK_PATHS[p.series]
    return [path for i, path in enumerate(paths) if i in ids]


def borrowed(size, printed):
    if size == DRAWN_SIZE:
        return None
    return dict(vendor='HIWIN', drawn='size '+DRAWN_SIZE, requested='size '+size, page=printed)


def drawing(code):
    p = parse(code)
    rail = p.kind != 'block'
    if rail:
        # The saved assembly edges belong to Rail, not Block 1. Compare that
        # body explicitly; block dimensions remain in the independent spec check.
        return dict(DRAWINGS['RGH', p.size], borrowed_drawing=borrowed(p.size, 166),
                    size_mm=(p.rail['WR'], p.rail['HR']),
                    origin_mm=(0, p.rail['HR']/2), plane='x', at=0, pad=.1,
                    source_html='HIWIN 2024 printed p.166; rail in the block end view, drawn as size 35')
    # Steel front faces, verified against inspect.measure boxes and model.edges.
    # L includes the separate end envelopes, whose edges are not in this reply.
    printed = 166 if p.series == 'RGH' else 168
    return dict(DRAWINGS[p.series, p.size], borrowed_drawing=borrowed(p.size, printed),
                size_mm=(p.block['W'], p.block['H']),
                origin_mm=(0, p.block['H']/2), plane='x', at=-p.block['L1']/2, pad=.1,
                source_html='HIWIN 2024 printed p.'+str(printed))


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    from runtime.proof.pdfvec import page_paths
    from .vector_measurements import scales, map_diagnostic
    paths = selected_paths(page_paths(str(pdf), spec['page']), code)
    # Block-only envelope starts at H1, while the drawing's H uses the rail base.
    p = parse(code)
    size = spec['size_mm']
    origin = spec['origin_mm']
    if p.kind == 'block':
        size = (p.block['W'], p.block['H']-p.block['H1'])
        origin = (0, (p.block['H']+p.block['H1'])/2)
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        size, origin, paths=paths)
    return mirrored(map_diagnostic(result, scales(paths, spec, *size)))


def mirrored(result):
    """The catalog looks from the grease nipple end (-X), a section on an X plane from +X: the drawing's left is +Y."""
    ox = result['origin_mm'][0]

    def point(q):
        return (2*ox - q[0], q[1])

    def segments(items):
        return [[kind, [point(q) for q in points]] for kind, points in items]
    result['segments'] = segments(result['segments'])
    result['all_paths_mm'] = [[op, width, segments(items)] for op, width, items in result['all_paths_mm']]
    result['clip_mm'] = [point(q) for q in result['clip_mm']]
    a, b, c, d, e, f = result['raster_transform']
    result['raster_transform'] = [-a, b, c, d, 2*ox - e, f]
    return result


def dimensions(code, props, drw):
    p = parse(code)
    u0, u1, v0, v1 = props['bbox']
    # Section coordinates on an X plane are global Y/Z. H is measured
    # from the rail-base datum, even when the standalone block has no rail.
    # Subtracting the lower bound would incorrectly report H-H1 as H.
    if p.kind != 'block':
        return [dict(item=k, tier=1, printed=p.rail[k], drawing=None, ours=v,
                     tol=.005, note='Printed rail table; section is Rail only')
                for k, v in [('WR', u1-u0), ('HR', v1-v0)]]
    values = [('W', p.block['W'], u1-u0, 'Printed table width'),
              ('H', p.block['H'], v1, 'Printed top height from rail-base datum')]
    if p.kind == 'block':
        values.append(('H1', p.block['H1'], v0,
                       'Printed block underside height from rail-base datum'))
    # An assembly section includes the rail down to Z=0. Its envelope cannot
    # establish the block underside, so H1 remains in the independent checker.
    return [dict(item=label, tier=1, printed=expected, drawing=None,
                 ours=actual, tol=.005, note=note)
            for label, expected, actual, note in values]


def independent(code, props, build):
    return []


def mass_notes(code):
    """Expose printed masses without inventing an actual value or density.

    The independent-table interface requires a numeric actual value even for a
    GAP. Keep unavailable masses in explicit notes and in the spec GAP rows,
    rather than supplying a dummy mass that would produce a false difference.
    """
    from runtime.table import read_csv
    from .catalogue import DATA, RAIL_KG_M_BOTTOM
    part = parse(code)
    rows = read_csv(DATA/'supplement.csv')
    result = []
    if part.kind != 'block':
        row = next(r for r in rows if r['size'] == part.size)
        mass, page = row['rail_kg_m'], row['page']
        if part.rail_mount == 'T':
            mass, page = RAIL_KG_M_BOTTOM[part.size], 'p.171 table (6)'
        result.append(
            f"GAP: rail mass per length, printed {mass} kg/m "
            f"({row['source']} {page}); total for {part.rail_length:g} mm "
            f"is {float(mass)*part.rail_length/1000:g} kg. "
            'No measured mass: no cited density; roller tracks and reliefs are omitted.')
    if part.block:
        row = next(r for r in rows if r['size'] == part.size
                   and r['series'] == part.series and r['load'] == part.load)
        for i in range(part.n_blocks):
            result.append(
                f"GAP: Block {i+1} mass, printed {row['block_kg']} kg "
                f"({row['source']} {row['page']}). No measured mass: no cited "
                'density or material split for the approximate end components; '
                'roller tracks and internal reliefs are omitted.')
    return result


def notes(code, props, drw):
    ratio = drw.get('scale_x_vs_y')
    scale_note = ('GAP: end-view x/y scale ratio has not been measured.' if ratio is None else
                  f'End-view x/y scale ratio: {ratio:.6f} (1 is undistorted). Separate printed W and H scales normalize vectors and raster for diagnosis; no tuning or back-solve.')
    return [
        'One end view is printed for all sizes. It is drawn to scale as size 35. The rail outline is measured from it and scaled to the printed WR and HR of the other sizes, so for those it is approximate appearance.',
        'Steel front face for standalone blocks; rail end face for rails and assemblies. Assembly block faces are not present in the saved edges reply. Spec checks and pictures cover the full assembly.',
        'Catalog nipple, seal, interior, hidden and dimension lines are excluded from the rail outline. Rail waist, flanks and base relief use the measured outline; the block channel follows it at 0.3 mm and leaves out the seal.',
        scale_note,
        (f"Half-stroke reading uncertainty: X ±{drw['uncertainty_x']:.6f} mm; Y ±{drw['uncertainty_y']:.6f} mm. Separate printed W/H scales; diagnostic envelope only."
         if 'uncertainty_x' in drw else 'GAP: half-stroke reading uncertainty unavailable.'),
        'GAP: the block channel is not drawn (the end seal hides it). The RGW underside slope and the pockets below the outer bores are measured from the p.168 end and side views; the section at the end face does not cut the pockets.',
        'Standalone block section has no rail. End-view overlay is diagnostic until a like-for-like exterior face and path selection are proved.',
    ] + mass_notes(code)


def rail_recipe_distances(pdf, size):
    """Sample the recipe's rail sketch against PDF vectors without building.

    This reports approximation error in the requested WR/HR coordinate frame;
    the drawing itself is to scale as size 35.
    """
    import ast
    import json
    import operator
    from pathlib import Path
    from runtime.proof.pdfvec import page_paths
    from runtime.proof.compare import _Segs
    from .catalogue import RAILS
    from .vector_measurements import scales
    rail = RAILS[str(size)]
    env = {'rail_width': rail['WR'], 'rail_height': rail['HR']}
    operators = {ast.Add: operator.add, ast.Sub: operator.sub,
                 ast.Mult: operator.mul, ast.Div: operator.truediv}

    def value(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.Name):
            return env[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in operators:
            return operators[type(node.op)](value(node.left), value(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -value(node.operand)
        raise ValueError('Unsupported rail sketch expression')

    recipe = Path(__file__).resolve().parents[1]/'parametric/rg-rail-0/rg-rail-0.recipe.json'
    commands = json.loads(recipe.read_text())['commands']
    index = next(i for i, c in enumerate(commands)
                 if c['command'] == 'sketch.create' and c['params']['name'] == 'Rail measured section')
    points = [[value(ast.parse(q, mode='eval').body) for q in p]
              for p in commands[index+1]['params']['points']]
    points.append(points[0])
    spec = DRAWINGS['RGH', str(size)]
    paths = selected_paths(page_paths(str(pdf), spec['page']), f'RGR{size}R1020')
    scale = scales(paths, spec, rail['WR'], rail['HR'])
    x0, y0, x1, y1 = scale['bbox_pt']
    polys = [[((p[0]-(x0+x1)/2)/scale['scale_x'], (y1-p[1])/scale['scale_y'])
              for p in item[1:]] for path in paths for item in path['items']]

    def samples(polylines):
        return [(a[0]+(b[0]-a[0])*t/100, a[1]+(b[1]-a[1])*t/100)
                for poly in polylines for a, b in zip(poly, poly[1:]) for t in range(101)]

    source, ours = _Segs(polys), _Segs([points])
    return dict(ours_to_source=max(source.dist(p) for p in samples([points])),
                source_to_ours=max(ours.dist(p) for p in samples(polys)),
                line_width=2*max(scale['uncertainty_x'], scale['uncertainty_y']))
