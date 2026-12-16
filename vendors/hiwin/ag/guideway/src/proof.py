"""Rail end section against the lower rail drawn in the p.210 end views.

The section is the X rail 1 start face (plane x = 0). The page draws one H type
(AG20H proportions) and one C type (AG25C proportions) end view at one scale.
Only the rail's own outline segments are compared: the block channel, the
hidden mounting hole and the dimension lines are other widths or other places.
AG30 has no view of its own, so the C type view is read on two axes with the
AG30 printed WR and HR; that comparison is a diagnostic, not a match claim.
"""
from .catalogue import SIZES, parse, read, station

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
PT_PER_MM = 0.89141
# Rail center and base of each drawn view, in page points from the top left.
VIEWS = {'20': dict(clip=[125, 246, 152, 265], center=138.13, base=263.54),
         '25': dict(clip=[122, 478, 152, 503], center=136.55, base=501.36)}
DRAWINGS = {
    size: dict(url=URL, page=212, clip=VIEWS['20' if size == '20' else '25']['clip'],
               stroke_pt=0.475, size_mm=(float(SIZES[model]['WR']), float(SIZES[model]['HR'])))
    for size, model in (('20', 'AG20H'), ('25', 'AG25C'), ('30', 'AG30C'))
}


def drawing(code):
    size = parse(code).model[2:4]
    return dict(DRAWINGS[size], borrowed_drawing=(dict(vendor='HIWIN', drawn='AG25', requested='AG30', page=210) if size == '30' else None), plane='x', at=0, pad=2.0, source_html='HIWIN G99TE24-2410 p.210')


# Drawn AG25 rail lines whose ends are no profile vertices, in mm from the rail
# center and base (p.210): the relief notch in the base (not modeled), and the
# line under the flank, which runs on from the rail's corner to the seal's.
NOTCH_ENDS = [(2.25, 0.0), (1.75, 0.5)]
FLANK_CORNER, SEAL_CORNER = (11.5, 6.04), (12.1, 5.45)


def vertices(size):
    """Drawn rail vertices in page points, from the drawn-only profile table."""
    drawn = '20' if size == '20' else '25'
    view = VIEWS[drawn]
    points = [(float(r['u']), float(r['w'])) for r in read('profile.csv')
              if r['size'] == drawn and r['outline'] == 'rail']
    points.append((points[0][0], 0.0))
    if drawn == '25':
        points += NOTCH_ENDS
    return [(view['center'] + sign * u * PT_PER_MM, view['base'] - w * PT_PER_MM)
            for u, w in points for sign in (-1, 1)]


def cut_at_flank(point):
    """Pull the far end of the line under the flank back to the rail's corner."""
    view = VIEWS['25']
    for sign in (-1, 1):
        x, y = (view['center'] + sign * SEAL_CORNER[0] * PT_PER_MM, view['base'] - SEAL_CORNER[1] * PT_PER_MM)
        if abs(point[0] - x) <= 0.1 and abs(point[1] - y) <= 0.1:
            return (view['center'] + sign * FLANK_CORNER[0] * PT_PER_MM, view['base'] - FLANK_CORNER[1] * PT_PER_MM)
    return point


def rail_paths(paths, size, stroke_pt, tolerance=0.45):
    """Outline paths whose every end point is a drawn rail vertex."""
    known = vertices(size)

    def near(point):
        return any(abs(point[0] - x) <= tolerance and abs(point[1] - y) <= tolerance for x, y in known)

    if size != '20':
        paths = [dict(path, items=[(item[0], *map(cut_at_flank, item[1:])) if item[0] == 'l' else item
                                   for item in path['items']]) for path in paths]

    return [path for path in paths
            if path['op'] in ('stroke', 'fillstroke') and abs(path['width'] - stroke_pt) <= 0.01
            and all(near(item[1]) and near(item[-1]) for item in path['items'])]


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    from runtime.proof.pdfvec import page_paths
    part = parse(code)
    values = SIZES[part.model]
    half_gap = station(values) / 2 if part.blocks == 2 else 0
    origin = (part.y_length / 2 - half_gap, float(values['HR']) / 2)
    paths = rail_paths(page_paths(str(pdf), spec['page']), part.model[2:4], spec['stroke_pt'])
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'], spec['size_mm'], origin, paths=paths)
    return two_axis(result, origin)


def two_axis(result, origin):
    """Scale each axis from its own printed dimension (WR across, HR up)."""
    ratio = result['scale_x_vs_y']
    factors = ((1 + ratio) / (2 * ratio), (1 + ratio) / 2)

    def stretch(point):
        return tuple(o + (q - o) * f for q, o, f in zip(point, origin, factors))

    result['segments'] = [[kind, [stretch(q) for q in points]] for kind, points in result['segments']]
    # Preserve a conservative half-stroke band after anisotropic calibration.
    result['stroke_mm'] *= max(factors)
    result['all_paths_mm'] = [
        [op, width * max(factors), [[kind, [stretch(q) for q in points]]
                                  for kind, points in items]]
        for op, width, items in result.get('all_paths_mm', [])]
    return result


def dimensions(code, props, drw):
    part = parse(code)
    values = SIZES[part.model]
    u0, u1, v0, v1 = props['bbox']
    return [dict(item=key, tier=1, printed=float(values[key]), drawing=None, ours=actual, tol=0.005,
                 note='Printed p.210 value')
            for key, actual in (('WR', u1 - u0), ('HR', v1 - v0))]


def independent(code, props, build):
    return []  # The chapter prints no mass and no rail section property.


def notes(code, props, drw):
    part = parse(code)
    out = [f'Drawing x/y scale ratio {drw["scale_x_vs_y"]:.4f} from the printed WR and HR.',
           'Rail side profile and ball grooves are drawn-only values (half line width 0.27 mm).',
           'Each drawing axis is calibrated independently; the stroke band uses the larger axis conversion.',
           'The relief notch drawn in the middle of the AG25 rail base is not modeled; no full outline match is claimed.']
    if part.model.startswith('AG30'):
        out.append('AG30 has no end view of its own: the AG25C view is scaled to AG30 WR and HR; diagnostic only.')
    return out
