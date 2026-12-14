"""End-section overlays against the catalog's vector end views, pp.103-106.

One drawing per block family and size; like with like: a model end section
against the end view. The square end view and the flange end views are drawn
at size 25; other sizes reuse them with their own printed two-axis scale, and
the x/y ratio is reported. The catalog prints no end view of a rail alone, so
the rail overlay keeps only the rail's paths inside the p.103 end view.
"""
from .catalogue import read, RAILS
from .guideway import parse, DRAWN

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Printed page: clip in page points (top-left origin), checked with tools/proof strokes.
VIEWS = {
    'H': (103, [108.5, 293.0, 176.0, 349.0]),
    'WA': (104, [91.5, 294.5, 183.0, 342.5]),
    'WB': (105, [123.5, 290.9, 215.5, 339.0]),
    'WC': (106, [94.5, 283.5, 184.0, 330.5]),
}
RAIL_VIEW = (103, [126.0, 317.5, 159.0, 349.0])
# The p.103 rail section: center x and bottom y in points, points per mm.
RAIL_DATUM = (142.375, 348.35, 1.3622)
STROKE = .5
# The drawn underside of the block in each view (points): a block alone keeps
# only what lies above it, which drops the rail and its hidden hole lines.
BLOCK_BOTTOM = {'H': 340.86, 'WA': 334.61, 'WB': 331.09, 'WC': 322.56}


def entry(printed, clip):
    """PDF page index (zero based) = printed page + 2."""
    return dict(url=URL, page=printed+2, clip=list(clip), stroke_pt=STROKE, printed=printed)


DRAWINGS = {(view, size): entry(*spec) for view, spec in VIEWS.items() for size in RAILS}
DRAWINGS.update({('rail', size): entry(*RAIL_VIEW) for size in RAILS})


def view_of(part):
    if part.kind == 'rail':
        return 'rail'
    return 'H' if part.family == 'H' else 'W'+part.block[-1]


def rail_polyline():
    """The drawn rail outline in page points, both halves, from data/profiles.csv."""
    points = [(float(r['y']), float(r['z'])) for r in read('profiles.csv').values()
              if r['profile'] == 'rail']
    cx, bottom, scale = RAIL_DATUM
    closed = points + [(-y, z) for y, z in reversed(points)]
    return [(cx+y*scale, bottom-z*scale) for y, z in closed+closed[:1]]


def near_rail(point, polyline, tolerance=.45):
    x, y = point
    for (ax, ay), (bx, by) in zip(polyline, polyline[1:]):
        dx, dy = bx-ax, by-ay
        length = dx*dx+dy*dy
        t = 0.0 if not length else max(0.0, min(1.0, ((x-ax)*dx+(y-ay)*dy)/length))
        if (x-ax-t*dx)**2+(y-ay-t*dy)**2 <= tolerance**2:
            return True
    return False


def select(paths, keep_rail, bottom=None):
    """Keep the path items on the rail outline, or all the others above `bottom`."""
    polyline = rail_polyline()
    result = []
    for path in paths:
        items = [item for item in path['items']
                 if (near_rail(item[1], polyline) and near_rail(item[-1], polyline)) == keep_rail
                 and (bottom is None or max(point[1] for point in item[1:]) <= bottom+.3)]
        if items:
            result.append(dict(path, items=items))
    return result


def drawing(code):
    part = parse(code)
    # Assemblies use the rail end: block and rail ends are not coplanar.
    rail_only = part.kind != 'block'
    spec = DRAWINGS['rail' if rail_only else view_of(part), part.size]
    if rail_only:
        rail = RAILS[part.size]
        size = (float(rail['WR']), float(rail['HR']))
        origin, at = (0, size[1]/2), 0.0
    else:
        from .catalogue import BLOCKS
        block = BLOCKS[part.block]
        width, top, bottom = float(block['W']), float(block['H']), float(block['H1'])
        size, origin = (width, top-bottom), (0, (top+bottom)/2)
        at = -float(block['L1'])/2
    result = dict(spec, size_mm=size, origin_mm=origin, plane='x', at=at, pad=.1,
                  source_html=f'HIWIN G99TE24-2410 printed p.{spec["printed"]}, end view')
    result['rail_only'] = rail_only
    result['block_only'] = part.kind == 'block'
    result['block_bottom'] = BLOCK_BOTTOM.get(view_of(part))
    return result


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    paths = None
    if spec['rail_only'] or spec['block_only']:
        from runtime.proof.pdfvec import page_paths
        paths = page_paths(str(pdf), spec['page'])
        if spec['rail_only']:
            paths = select(paths, True)
        else:
            # The rail outline is elsewhere on the p.104-106 views, so the
            # underside alone separates block and rail there.
            paths = select(paths, False, spec['block_bottom'])
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'], paths=paths)


def dimensions(code, props, drw):
    part = parse(code)
    u0, u1, v0, v1 = props['bbox']
    if part.kind != 'block':
        rail = RAILS[part.size]
        rows = [('WR', float(rail['WR']), u1-u0), ('HR', float(rail['HR']), v1-v0)]
    else:
        from .catalogue import BLOCKS
        block = BLOCKS[part.block]
        height = float(block['H']) - float(block['H1'])
        rows = [('W', float(block['W']), u1-u0),
                ('H - H1', height, v1-v0)]
    return [dict(item=label, tier=1, printed=printed, drawing=None, ours=ours, tol=.005,
                 note='Printed table value') for label, printed, ours in rows]


def independent(code, props, build):
    return []  # No stated density: mass stays a declared GAP (see check.py).


def notes(code, props, drw):
    part = parse(code)
    text = [
        f'Overlay reference: size 25 catalog end view, rescaled to size {part.size}. '
        'Other sizes have no separate end-view artwork on these pages; this comparison '
        'does not independently establish their undimensioned profile.',
        f'Drawing x/y scale ratio: {drw["scale_x_vs_y"]:.5f} (1 means one scale); '
        f'half-stroke uncertainty {drw["stroke_mm"]/2:.3f} mm. Printed labels win; nothing is back-solved or tuned.',
        'Rail and channel profiles, end cap drop and width, side step and flange body are drawn-only values '
        'measured from the p.103/p.104 vectors (data/drawn.csv, data/profiles.csv).',
    ]
    if part.kind != 'rail':
        text += [
            'The end view also shows end cap screws, the grease nipple, seal lips and top surface recesses, '
            'which are not modeled. They remain unmatched by design.',
            'The catalog draws the depth T step lower than the printed T; the model follows the printed value.',
        ]
    if part.kind == 'assembly':
        text.append('Assembly overlay compares only the rail end at x = 0 with the rail paths '
                    'of the p.103 end view; it does not compare the block.')
    # Show the published evidence even though no independent mass can be
    # calculated without a sourced density. Never substitute a passing value.
    if part.kind != 'block':
        rail = RAILS[part.size]
        text.append(f'Mass GAP: rail {rail["rail_kg_m"]} kg/m, printed p.{rail["page"]} '
                    f'({rail["source"]}); the chapter states no density; no mass is compared.')
    if part.kind != 'rail':
        from .catalogue import BLOCKS
        block = BLOCKS[part.block]
        text.append(f'Mass GAP: block {block["block_kg"]} kg per block, printed p.{block["page"]} '
                    f'({block["source"]}); the chapter states no density; no mass is compared.')
    if part.kind == 'block':
        text.append('N GAP: a standalone block has no rail side from which to measure N; '
                    'the independent N measurement applies to assemblies only.')
    return text
