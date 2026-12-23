"""Diagnostic rail and block front sections, with retained top-view registrations."""
from .catalogue import parse

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Rail end view on printed p.58, vector coordinates audited with proof strokes.
# All sizes reuse the catalog's schematic; no tracing or fitted geometry.
DRAWINGS = {
    size: dict(url=URL, page=60, clip=[95, 378, 126, 402], stroke_pt=.5,
               size_mm=(width, height), origin_mm=(0, height/2))
    for size, width, height in [('15', 15, 12.5), ('20', 20, 15.5),
                                ('25', 23, 18), ('30', 28, 23), ('35', 34, 27.5)]
}


# Top views on printed pp.57-59, in PDF points. Each load and mounting
# variant uses its own artwork; the catalog repeats one schematic per size.
BLOCK_VIEWS = {
    ('EGH', 'C', 'A'): (59, [259.3, 222.8, 370.3, 286.8]),
    ('EGH', 'S', 'A'): (59, [424.6, 222.8, 504.5, 286.8]),
    ('EGW', 'C', 'A'): (60, [252.9, 211, 359.5, 304.5]),
    ('EGW', 'S', 'A'): (60, [408.5, 211, 484.3, 304.5]),
    ('EGW', 'C', 'B'): (61, [285.3, 198, 391.8, 292]),
    ('EGW', 'S', 'B'): (61, [440.3, 198, 516.3, 292]),
}
BLOCK_DRAWINGS = {
    (series, size, load, mount): dict(url=URL, page=page, clip=clip, stroke_pt=.5)
    for (series, load, mount), (page, clip) in BLOCK_VIEWS.items()
    for size in ('15', '20', '25', '30', '35')
}


# Front section clips exclude the rail below H1. Printed W and H-H1
# independently scale the section; load variants share the front artwork.
FRONT_VIEWS = {"A": (58, [63, 358, 157, 394]),
               "B": (59, [89, 349, 185, 384]),
               "H": (57, [84.8, 352, 149.6, 387.4])}
FRONT_DRAWINGS = {
    (series, size, load, mount): dict(
        url=URL, page=FRONT_VIEWS["H" if series == "EGH" else mount][0]+2,
        clip=FRONT_VIEWS["H" if series == "EGH" else mount][1], stroke_pt=.5)
    for series, size, load, mount in BLOCK_DRAWINGS
}


# S15 printed pp.57–59: front envelopes and rail hole proportions identify
# size 25 artwork: EGH W/(H-H1)=48/26, EGW=73/26; rail hole
# widths/WR=14.0485/29.3747 and 8.9399/29.3747 match 11/23 and 7/23.
def drawing(code):
    part = parse(code)
    borrowed = (dict(vendor='HIWIN', drawn='EG25',
                     requested=f'EG{part.size}',
                     page=(57 if part.kind == 'block' and part.series == 'EGH' else
                           59 if part.kind == 'block' and part.mount == 'B' else 58))
                if part.size != '25' else None)
    if part.kind == 'block':
        return dict(FRONT_DRAWINGS[part.series, part.size, part.load, part.mount],
                    borrowed_drawing=borrowed,
                    plane='x', at=-part.block['L1']/2, pad=.1,
                    size_mm=(part.block['W'], part.block['H']-part.block['H1']),
                    origin_mm=(0, (part.block['H']+part.block['H1'])/2),
                    source_html=f'S15 printed p.{FRONT_DRAWINGS[part.series, part.size, part.load, part.mount]["page"]-2}, '
                    f'{part.series}-{part.load}{part.mount} front section; schematic diagnostic')
    return dict(DRAWINGS[part.size], borrowed_drawing=borrowed,
                plane='x', at=0, pad=.1,
                source_html='S15 printed p.58, rail end section only')


def rail_paths(paths):
    """Exclude the surrounding seal lip from WR/HR calibration (S15 p.58).

    The outer lip is drawn in the same stroke as the rail. Its extrema are
    not the printed rail width. Retain only paths within the rail envelope;
    the 0.001 pt allowance covers rounded vector endpoints.
    """
    return [p for p in paths if all(
        95.561 <= q[0] <= 124.938 and 378.576 <= q[1] <= 401.440
        for item in p['items'] for q in item[1:])]


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    paths = None
    if parse(code).kind != 'block':
        from runtime.proof.pdfvec import page_paths
        paths = rail_paths(page_paths(str(pdf), spec['page']))
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'], paths=paths)
    # The shared runtime uses the mean scale. Recover the two printed-axis
    # scales without changing its measured ratio or the source artwork.
    ratio = result['scale_x_vs_y']
    scale_x = (1 + 1/ratio)/2
    scale_y = (1 + ratio)/2
    ox, oy = spec['origin_mm']
    def point(q):
        return [(q[0]-ox)*scale_x+ox, (q[1]-oy)*scale_y+oy]
    def segments(items):
        return [[kind, [point(q) for q in points]] for kind, points in items]
    result['segments'] = segments(result['segments'])
    # A stroke has different physical widths in the two axes. Use the larger
    # half-width as the conservative uncertainty, and retain both for audit.
    stroke = result['stroke_mm']
    result['stroke_axes_mm'] = [stroke*scale_x, stroke*scale_y]
    result['stroke_mm'] = max(result['stroke_axes_mm'])
    result['all_paths_mm'] = [
        [op, width*max(scale_x, scale_y), segments(items)]
        for op, width, items in result['all_paths_mm']]
    result['raster_clip_mm'] = result['clip_mm']
    # SVG raster coordinates point down; vector coordinates point up.
    result['raster_transform'] = [scale_x, 0, 0, scale_y,
                                  ox*(1-scale_x), oy*(scale_y-1)]
    # The block views look from the grease nipple end (-X), a section on an X plane from +X.
    if parse(code).kind == 'block':
        result = dr.mirrored(result)
    result['clip_mm'] = [point(q) for q in result['clip_mm']]
    return result


def dimensions(code, props, drw):
    part = parse(code)
    u0, u1, v0, v1 = props['bbox']
    if part.kind == 'block':
        page = 57 if part.series == 'EGH' else 59 if part.mount == 'B' else 58
        table = page-56
        return [dict(item=label, tier=1, printed=(part.block['H']-part.block['H1'] if label == 'H-H1' else part.block[label]), drawing=None,
                     ours=actual, tol=.005, note=f'S15 printed p.{page} table ({table}) block columns; H-H1 is the difference of printed datums')
                for label, actual in [('W', u1-u0), ('H-H1', v1-v0)]]
    return [dict(item=label, tier=1, printed=part.rail[label], drawing=None,
                 ours=actual, tol=.005, note='S15 printed p.57 table (1) rail columns')
            for label, actual in [('WR', u1-u0), ('HR', v1-v0)]]


def independent(code, props, build):
    return []  # Simplified raceways prevent mass verification; declared rows live in check.py.


def notes(code, props, drw):
    if parse(code).kind == 'block':
        return [
            'Diagnostic front-section artwork for the ordered mounting variant. Printed '
            'W across and H-H1 up set two independent scales; each axis independently places '
            'the outline in model YZ with the page raster. Schematic artwork is not a '
            'dimensioned profile; outline differences remain expected.',
            f"Drawing x/y scale ratio: {drw['scale_x_vs_y']:.5f}; "
            f"conservative half-stroke uncertainty: {drw['stroke_mm']/2:.4f} mm. "
            'The schematic is not to scale when this ratio differs from 1. No back-solving.',
            'Section at the steel front face X=-L1/2. End hardware and the smallest corner curves '
            'are omitted. On EGW blocks so is the ledge below T on one side face, a declared gap: that corner, up to 1 mm, is '
            'the largest outline difference. This overlay does not establish a catalog match.',
            'Mass is a declared GAP; no density or passing mass comparison is claimed.',
        ]
    return [
        'Diagnostic rail end section only; this does not prove block or assembly dimensions.',
        'Printed WR and HR set independent axes; the outline uses the two scales independently. '
        f"Drawing x/y scale ratio: {drw['scale_x_vs_y']:.5f} (1 means one scale).",
        'Rail raceways and the channel seal lip use approximate measured profile points; no drawing match claimed.',
        f"Half-stroke uncertainty at this size: {drw['stroke_mm']/2:.4f} mm. "
        'The catalog schematic is not to scale when its x/y ratio differs from 1; '
        'no back-solving was performed.',
        'Mass GAP: raceway and recirculation voids are not modeled; block plastic caps and seals are excluded.',
    ]


def recipe_profile(name, width, height):
    """Read the actual sketch expressions for a build-free appearance audit."""
    import json
    import re
    from pathlib import Path
    from runtime.table import read_csv
    from .catalogue import RAILS
    recipe = Path(__file__).resolve().parents[1] / 'parametric/eg-guideway/eg-guideway.recipe.json'
    commands = json.loads(recipe.read_text())['commands']
    waist = {r['size']: float(r['waist']) for r in read_csv(recipe.parents[2] / 'data/rail_waist.csv')}
    size = next((s for s, r in RAILS.items() if (r['WR'], r['HR']) == (width, height)), None)
    newest = re.compile(r'if\(ge\(shape_revision, \d+\), (.*), .*\)')      # the newest shape is the one inserted
    active = False
    for command in commands:
        if command['command'] == 'sketch.create':
            active = command['params']['name'] == name
        if active and command['command'] == 'sketch.line':
            env = dict(rail_w=width, rail_h=height, block_bottom=0,
                       rail_waist=waist.get(size, width*16.39996/23))
            return [tuple(eval(newest.sub(r'\1', str(x)), {'__builtins__': {}}, env) for x in point)
                    for point in command['params']['points']]
    raise ValueError(name)


def profile_source_distance(pdf):
    """Maximum sampled recipe-to-vector distance at the calibration size."""
    from math import hypot
    from runtime.proof.pdfvec import page_paths
    from runtime.proof.drawing import sample
    # Use the complete end view, including all drawn rail and seal-lip paths.
    paths = page_paths(str(pdf), 0)
    sx = 15 / (124.9365-95.5622)
    sy = 12.5 / (401.4381-378.5772)
    segments = []
    for path in paths:
        if abs(path['width']-.5) > .01:
            continue
        for item in path['items']:
            if all(90 < q[0] < 130 and 375 < q[1] < 403 for q in item[1:]):
                segments.append([item[0], [((q[0]-110.24935)*sx,
                                           (401.4381-q[1])*sy) for q in item[1:]]])
    source = sample(segments, 100)
    result = {}
    for name in ('RailEnvelopeSketch', 'block1RailChannelSketch'):
        points = recipe_profile(name, 15, 12.5)
        if 'Channel' in name:
            points = points[1:-1]  # Exclude the cutter's closure below H1.
        samples = [(a[0]+(b[0]-a[0])*t/20, a[1]+(b[1]-a[1])*t/20)
                   for a, b in zip(points, points[1:]) for t in range(21)]
        result[name] = max(min(hypot(x-u, y-v) for u, v in source)
                           for x, y in samples)
    return result
