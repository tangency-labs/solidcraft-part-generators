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
    if part.design_name == 'square_flange':
        raise ValueError('Square flange overlay not modeled: catalog corner outline requires vector measurement')
    if part.design_name == 'round_flange':
        return dict(ROUND_DRAWINGS[part.size], plane='x', at=0, pad=.1,
                    source_html='MISUMI 2019 US catalog, printed page 379; shared round flange outer rim only')
    if part.design_name == 'compact':
        return dict(COMPACT_DRAWINGS[part.size], plane='x',
                    at=float(part.spec['length'])/2, pad=.1,
                    source_html='MISUMI 2019 US catalog, printed page 376; shared outer rim only')
    if part.design_name == 'short':
        return dict(SHORT_DRAWINGS[part.size], plane='x',
                    at=float(part.spec['length'])/4, pad=.1,
                    source_html='MISUMI 2019 US catalog, printed page 374; shared outer rim only')
    return dict(DRAWINGS[part.size], plane='x', at=float(part.spec['length'])/2, pad=.1,
                source_html='MISUMI 2019 US catalog, printed page 375; shared end view compared at center land')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    from runtime.proof.pdfvec import page_paths, in_clip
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
    key = 'flange_h' if part.design_name == 'round_flange' else 'outer_d'
    return [dict(item='Outside diameter ' + axis, tier=1,
                 printed=float(part.spec[key]), drawing=None,
                 ours=value, tol=.005,
                 note='Nominal outer rim only; unilateral tolerance checked by spec checker')
            for axis, value in [('Y', u1-u0), ('Z', v1-v0)]]


def independent(code, props, build):
    # The proof renderer requires a numeric measured mass; none exists.
    # The independent checker records the printed mass as a runtime GAP.
    return []


def notes(code, props, drw):
    if parse(code).design_name == 'round_flange':
        return ['Page 379 shared round flange outer rim scaled by H on both axes; mounting holes require independent spec measurements.',
                'The axial view is not compared; undimensioned edge rounds and internal bearing components are not modeled. No drawn-only values inferred.',
                f"End-view x/y scale ratio: {drw.get('scale_x_vs_y', 1):.6f}; half-stroke uncertainty {drw.get('stroke_mm', 0)/2:.6f} mm."]
    if parse(code).design_name == 'compact':
        return ['Page 376 shared end view; outer rim only, scaled by D on both axes. The axial view is not compared.',
                'Chamfer legs use native straight seams when available; missing or ambiguous seams remain declared GAPs. Internal rolling elements and mass remain declared GAPs. No drawn-only dimensions inferred.']
    if parse(code).design_name == 'short':
        return ['Short outer-rim overlay only, scaled by D on both axes; no axial drawing match claimed.',
                'Section at one quarter length avoids the center groove and end rounds.',
                'Center groove R/f use native meridian seams when available; missing or ambiguous seams and mass remain declared GAPs.',
                f"End-view x/y scale ratio: {drw.get('scale_x_vs_y', 1):.6f}; half-stroke uncertainty {drw.get('stroke_mm', 0)/2:.6f} mm."]
    return [
        'Mass is a declared spec-check GAP: no cited density, and internal rolling elements and seals are omitted.',
        'Shared schematic end view scaled separately for each catalog size. Only the outer rim is compared; this is not a full bearing drawing match.',
        f"End-view x/y scale ratio: {drw.get('scale_x_vs_y', 1):.6f}. Half-stroke uncertainty: {drw.get('stroke_mm', 0)/2:.6f} mm. No drawn-only geometry or back-solve is inferred.",
        'Section at half the length intersects the center land at its full outside diameter. Rounded ends are outside this view. Bore, grooves and axial length require the independent spec checks; this view cannot prove them.',
        'Balls, seals and retainer paths are excluded because they are not modeled. Outer-rim scaling uses D on both axes and provides no independent dimension or mass validation.',
    ]
