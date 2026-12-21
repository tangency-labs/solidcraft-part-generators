"""Diagnostic cap end-face overlays against reused catalog artwork."""
import csv
from .guideway import BLOCKS, DATA, parse

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
with (DATA / 'endviews.csv').open(newline='') as stream:
    ENDVIEWS = {row['model']: row for row in csv.DictReader(stream)}

DRAWINGS = {
    key: dict(url=URL, page=int(row['page']) + 2,
              clip=[float(v) for v in row['clip'].split(',')],
              stroke_pt=float(row['stroke_pt']),
              size_mm=(float(BLOCKS[key]['W']), float(BLOCKS[key]['H'])),
              origin_mm=(0, float(BLOCKS[key]['H'])/2))
    for key, row in ENDVIEWS.items()
}

# A point on the cap boundary of each printed end view (PDF points): p.116 QEH, p.117 QEW-A, p.118 QEW-B.
CAP_SEEDS = {'116': (86.6478, 344.2187), '117': (139.1996, 357.8323), '118': (113.9284, 355.8179)}


def drawing(code):
    import json
    from pathlib import Path
    part = parse(code)
    if not part.block:
        raise ValueError('The catalog end view requires a block')
    root = Path(__file__).resolve().parents[5]
    build = json.loads((root / '.proof' / code / 'build.json').read_text())
    return dict(DRAWINGS[part.block], plane='y', at=end_plane(build),
                **view_metadata(part.block), pad=.15,
                source_html='HIWIN G99TE24-2410, printed p.' + ENDVIEWS[part.block]['page'])


def notes(code, props, drw):
    part = parse(code)
    result = [
        'Diagnostic end-cap face only; no combined assembly outline or match claim. No model coordinates are moved or scaled.',
        'The catalog reuses size-30 artwork for other sizes; the proportions are recorded in endviews.csv.',
        'Catalog lines not modeled: center roof lip, rounded upper corners, seal lips and end hardware.',
        'Only the connected cap boundary is compared; rail, steel outline, fittings, holes and dimension lines are excluded.',
        'GAP: the supplied chapter gives masses but no material density. No density fitted to model volume.',
    ]
    if part.block:
        row = ENDVIEWS[part.block]
        result.append(
            f"Printed p.{row['page']} end view: x scale {row['scale_x_pt_mm']} pt/mm "
            f"from W, y scale {row['scale_y_pt_mm']} pt/mm from H; "
            f"x/y scale ratio {row['scale_x_vs_y']}. "
            f"Conservative half-stroke uncertainty {row['half_stroke_mm']} mm. "
            'Reused schematic artwork; printed labels win. The view includes the rail and end hardware; '
            'a bare block center section is not a like-for-like comparison.')
    return result


def end_plane(build):
    """Back end of the selected cap, from inspect.measure, verified by edges."""
    from runtime.proof.section import properties
    body = build['edges']['body']
    matches = [b for b in build['measure']['bodies'] if b['name'] == body]
    if len(matches) != 1 or not body.endswith('capA'):
        raise ValueError('Expected the measured first end cap')
    at = matches[0]['bbox']['max'][1]
    properties(build['edges'], 'y', at)  # Reject a plane without a closed face.
    return at


def cap_paths(paths, seed, stroke=.5):
    """Connected printed cap boundary, excluding detached hardware and annotations."""
    candidates = [p for p in paths if p['op'] in ('stroke', 'fillstroke')
                  and abs(p['width'] - stroke) <= .01]
    points = [seed]
    selected = []
    def near(a, b):
        return max(abs(a[i] - b[i]) for i in (0, 1)) < .003
    while True:
        found = [p for p in candidates if any(near(q, v) for q in points
                 for item in p['items'] for v in (item[1], item[-1]))]
        if not found:
            return selected
        for p in found:
            candidates.remove(p)
            selected.append(p)
            points.extend(v for item in p['items'] for v in (item[1], item[-1]))


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    from runtime.proof.pdfvec import page_paths, in_clip
    paths = [p for p in page_paths(str(pdf), spec['page']) if in_clip(p, spec['clip'])]
    # Calibrate from the entire printed W/H view before selecting cap lines.
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'], paths=paths)
    seed = CAP_SEEDS[ENDVIEWS[parse(code).block]['page']]
    selected = cap_paths(paths, seed)
    if not selected:
        raise ValueError('No connected catalog cap boundary')
    cx, cy = result['centre_pt']
    scale = result['pt_per_mm']
    ox, oy = spec['origin_mm']
    def tr(q):
        return ((q[0]-cx)/scale+ox, -(q[1]-cy)/scale+oy)
    result['segments'] = [[it[0], [tr(q) for q in it[1:]]] for p in selected for it in p['items']]
    # Y sections use (Z, X), whereas the catalog uses (X, Z).
    def swap(q):
        return (q[1], q[0])
    def segments(items):
        return [[k, [swap(q) for q in pts]] for k, pts in items]
    result['segments'] = segments(result['segments'])
    result['all_paths_mm'] = [[op, w, segments(items)] for op, w, items in result['all_paths_mm']]
    result['raster_clip_mm'] = result['clip_mm']
    result['raster_transform'] = [0, -1, -1, 0, 0, 0]
    result['clip_mm'] = [swap(q) for q in result['clip_mm']]
    return result


def dimensions(code, props, drw):
    return []  # A cap face cannot establish the printed assembly envelope.


def independent(code, props, build):
    return []  # No published cap section properties or density.


def measured_cap_segments(model):
    """Read measured size-30 cap paths, calibrated to the requested W and H.

    Cubic rows are Bezier control points, not polygon vertices. These paths
    include connected lip details and require boundary selection before use
    as a closed modeling sketch.
    """
    shape = 'QEH30CA' if model.startswith('QEH') else 'QEW30CA'
    drawn, target = BLOCKS[shape], BLOCKS[model]
    factors = (float(target['W']) / float(drawn['W']),
               float(target['H']) / float(drawn['H']))
    groups = {}
    with (DATA / 'profile.csv').open(newline='') as stream:
        for row in csv.DictReader(stream):
            if not row['outline'].startswith(shape + '-cap-'):
                continue
            kind = row['outline'].rsplit('-', 1)[1]
            key = (int(row['segment']), kind)
            groups.setdefault(key, []).append((int(row['point']),
                (float(row['u']) * factors[0], float(row['w']) * factors[1])))
    return [[kind, [point for _, point in sorted(points)]]
            for (_, kind), points in sorted(groups.items())]


def measured_rail_points(model):
    """Appearance-only p.116 size-30 rail, scaled to printed WR and HR."""
    target = BLOCKS[model]
    drawn = BLOCKS['QEH30CA']
    with (DATA / 'profile.csv').open(newline='') as stream:
        return [(float(row['u']) * float(target['WR']) / float(drawn['WR']),
                 float(row['w']) * float(target['HR']) / float(drawn['HR']))
                for row in csv.DictReader(stream) if row['outline'] == 'rail-l']


def view_metadata(model):
    """All three end views have size-30 W/H proportions (endviews.csv)."""
    if BLOCKS[model]['size'] == '30':
        return {}
    return {'borrowed_drawing': dict(vendor='HIWIN', drawn=model[:3]+'30',
            requested=model, page=ENDVIEWS[model]['page'])}
