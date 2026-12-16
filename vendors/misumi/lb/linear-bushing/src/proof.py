"""Per-size outer-rim overlays of the shared page 375 end view.

This view proves only the outside diameter. Seal and ball paths do not
represent the simplified shaft bore and are deliberately excluded.
"""
from .bushing import parse, SIZES, SHORT_SIZES, COMPACT_SIZES, FLANGE_SIZES

DRAWINGS = {
    key: dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_0374.pdf',
              page=0, clip=[1024, 221, 1059, 256], stroke_pt=.567,
              size_mm=(float(row['outer_d']), float(row['outer_d'])),
              origin_mm=(0, 0))
    for key, row in SIZES.items()
}

SHORT_DRAWINGS = {
    key: dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_0374.pdf',
              page=0, clip=[363, 152, 407, 196], stroke_pt=.567,
              size_mm=(float(row['outer_d']), float(row['outer_d'])),
              origin_mm=(0, 0))
    for key, row in SHORT_SIZES.items()
}


COMPACT_DRAWINGS = {
    key: dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_0376.pdf',
              page=0, clip=[491, 162, 524, 195], stroke_pt=.567,
              size_mm=(float(row['outer_d']), float(row['outer_d'])),
              origin_mm=(0, 0))
    for key, row in COMPACT_SIZES.items()
}


ROUND_DRAWINGS = {
    key: dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_0378.pdf',
              page=0, clip=[744, 337, 808, 400], stroke_pt=.567,
              size_mm=(float(row['flange_h']), float(row['flange_h'])),
              origin_mm=(0, 0))
    for key, row in FLANGE_SIZES.items()
}


def drawing(code):
    part = parse(code)
    if part.design_name == 'square-flange':
        return dict(ROUND_DRAWINGS[part.size], clip=[832, 335, 898, 401],
                    plane='x', at=0, pad=.1, schematic=True,
                    source_html='MISUMI 2019 US catalog, printed page 379; shared square flange end view')
    if part.design_name == 'round-flange':
        return dict(ROUND_DRAWINGS[part.size], plane='x', at=0, pad=.1,
                    source_html='MISUMI 2019 US catalog, printed page 379; shared round flange outer rim only')
    if part.design_name == 'compact':
        return dict(COMPACT_DRAWINGS[part.size], plane='x',
                    at=float(part.spec['end_c']), pad=.1,
                    source_html='MISUMI 2019 US catalog, printed page 376; shared outer rim only')
    if part.design_name == 'short':
        return dict(SHORT_DRAWINGS[part.size], plane='x',
                    at=float(part.spec['end_r']), pad=.1,
                    source_html='MISUMI 2019 US catalog, printed page 374; shared outer rim only')
    return dict(DRAWINGS[part.size], plane='x', at=float(part.spec['end_r']), pad=.1,
                source_html='MISUMI 2019 US catalog, printed page 375; shared end view compared at the first tangent rim')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    from runtime.proof.pdfvec import page_paths, in_clip
    if parse(code).design_name == 'square-flange':
        return square_outline(code, pdf, spec)
    candidates = []
    for path in page_paths(str(pdf), spec['page']):
        if (path['op'] not in ('stroke', 'fillstroke')
                or not in_clip(path, spec['clip'])
                or abs(path['width'] - spec['stroke_pt']) > .002):
            continue
        points = [q for item in path['items'] for q in item[1:]]
        width = max(q[0] for q in points) - min(q[0] for q in points)
        height = max(q[1] for q in points) - min(q[1] for q in points)
        # A complete round path has equal spans. This rejects the broken
        # retainer/seal arcs and selects the largest complete circle.
        if width > 0 and abs(width - height) < .01:
            candidates.append((width, path))
    if not candidates:
        raise ValueError('No complete outer-rim circle in the catalog clip')
    perimeter = max(candidates, key=lambda item: item[0])[1]
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'], paths=[perimeter])


def dimensions(code, props, drw):
    part = parse(code)
    u0, u1, v0, v1 = props['bbox']
    key = ('square_w' if part.design_name == 'square-flange' else
           'flange_h' if part.design_name == 'round-flange' else 'outer_d')
    return [dict(item=('Square width ' if key == 'square_w' else 'Outside diameter ') + axis, tier=1,
                 printed=float(part.spec[key]), drawing=None,
                 ours=value, tol=.005,
                 note='Nominal outer rim only; unilateral tolerance checked by spec checker')
            for axis, value in [('Y', u1-u0), ('Z', v1-v0)]]


def independent(code, props, build):
    # The proof renderer requires a numeric measured mass; none exists.
    # The independent checker records the printed mass as a runtime GAP.
    return []


def notes(code, props, drw):
    if parse(code).design_name == 'square-flange':
        return ['Shared square flange artwork, rotated into model axes; scale comes from the separation of opposite straight sides (printed square width).',
                'Rounded catalog corners differ from the simplified square model. Holes, bore and counterbores are not part of the outer-outline comparison; see spec checks.']
    if parse(code).design_name == 'round-flange':
        return ['Page 379 shared round flange outer rim scaled by H on both axes; mounting holes require independent spec measurements.',
                'Axial overlay, undimensioned edge rounds and internal bearing components remain pending. No drawn-only values inferred.',
                f"End-view x/y scale ratio: {drw.get('scale_x_vs_y', 1):.6f}; half-stroke uncertainty {drw.get('stroke_mm', 0)/2:.6f} mm."]
    if parse(code).design_name == 'compact':
        return ['Page 376 shared end view; outer rim only, scaled by D on both axes. Axial overlay pending.',
                'Chamfer legs use native straight seams when available; missing or ambiguous seams remain declared GAPs. Internal rolling elements and mass remain declared GAPs. No drawn-only dimensions inferred.']
    if parse(code).design_name == 'short':
        return ['Short outer-rim overlay only, scaled by D on both axes; no axial drawing match claimed.',
                'Plane at the first end-round tangent rim, confirmed by native edges; this is not an interior cut.',
                'Center groove R/f use native meridian seams when available; missing or ambiguous seams and mass remain declared GAPs.',
                f"End-view x/y scale ratio: {drw.get('scale_x_vs_y', 1):.6f}; half-stroke uncertainty {drw.get('stroke_mm', 0)/2:.6f} mm."]
    return [
        'Mass is a declared spec-check GAP: no cited density, and internal rolling elements and seals are omitted.',
        'Shared schematic end view scaled separately for each catalog size. Only the outer rim is compared; this is not a full bearing drawing match.',
        f"End-view x/y scale ratio: {drw.get('scale_x_vs_y', 1):.6f}. Half-stroke uncertainty: {drw.get('stroke_mm', 0)/2:.6f} mm. No drawn-only geometry or back-solve is inferred.",
        'Plane at the first end-round tangent rim, confirmed by native edges; rounded ends are outside this view. Bore, grooves and axial length require the independent spec checks; this view cannot prove them.',
        'Balls, seals and retainer paths are excluded because they are not modeled. Outer-rim scaling uses D on both axes and provides no independent dimension or mass validation.',
    ]


def square_outline(code, pdf, spec):
    """Keep all four outside sides/corners, excluding holes and dimension arrows.

    The shared drawing is turned 45 degrees. Set scale from the straight
    sides, rather than stretching the rounded corner bounding box to a square.
    """
    import math
    from runtime.proof import drawing as dr
    from runtime.proof.pdfvec import page_paths, in_clip
    paths = []
    center = (865.1, 368.2)
    for path in page_paths(str(pdf), spec['page']):
        if (path['op'] not in ('stroke', 'fillstroke') or
                abs(path['width'] - spec['stroke_pt']) > .002 or
                not in_clip(path, spec['clip'])):
            continue
        ends = [q for item in path['items'] for q in (item[1], item[-1])]
        if ends and all(math.dist(q, center) > 28 for q in ends):
            paths.append(path)
    if len(paths) != 6:
        raise ValueError('Expected all square flange sides and corner paths')
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        (1, 1), (0, 0), paths=paths)
    # Native PDF points, y up. Opposite straight sides bound x+y.
    lines = [item for path in paths for item in path['items'] if item[0] == 'l']
    intercepts = [item[1][0] - item[1][1] for item in lines]
    span = (max(intercepts) - min(intercepts)) / math.sqrt(2)
    scale = float(parse(code).spec['square_w']) / span
    old_scale = result['pt_per_mm']
    factor = scale * old_scale
    c = math.sqrt(.5)
    def turn(q):
        return (factor*c*(q[0]+q[1]), factor*c*(-q[0]+q[1]))
    result['segments'] = [[kind, [turn(q) for q in points]] for kind, points in result['segments']]
    result['all_paths_mm'] = [[op, w*factor, [[k, [turn(q) for q in pts]] for k, pts in items]]
                              for op, w, items in result['all_paths_mm']]
    result['raster_clip_mm'] = result['clip_mm']
    result['raster_transform'] = [factor*c, factor*c, -factor*c, factor*c, 0, 0]
    # Keep the raster's original scale for padding before the affine map.
    (x0, y0), (x1, y1) = result['clip_mm']
    corners = [turn((x, y)) for x in (x0, x1) for y in (y0, y1)]
    result['clip_mm'] = [(min(q[0] for q in corners), min(q[1] for q in corners)),
                         (max(q[0] for q in corners), max(q[1] for q in corners))]
    result['stroke_mm'] *= factor
    return result
