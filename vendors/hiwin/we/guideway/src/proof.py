"""End-view overlays for WE blocks (pp.73-74) and rails (pp.73,75).

The catalog reuses schematic end views across sizes. The comparison keeps one
isotropic scale (the mean of the two printed-dimension scales): stretching the
artwork independently in X and Y would hide distortion. PDF dependencies are
loaded by the proof runner, never by these hooks.
"""
from .catalogue import BLOCKS, BOTTOM, parse

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Printed p.N is PDF page N+3 (zero-based index N+2) in the complete catalog.
# Clips are in PDF points, checked with tools/proof strokes on the single-page
# extracts; each holds only the part outline, not the dimension lines.
RAIL_DRAWING = dict(url=URL, page=77, clip=[123, 181, 218, 216], stroke_pt=.5)
# Block end views: the printed view each model uses and the sizes it depicts.
END_VIEWS = {
    ('H', 17): (75, [208.8, 153.8, 281.0, 178.9], 17),
    ('H', 21): (75, [214.0, 340.4, 281.6, 367.3], 21),
    ('H', 27): (75, [194.2, 551.5, 283.4, 590.5], 27),
    ('W', 17): (76, [183.5, 270.3, 272.1, 296.0], 17),
    ('W', 27): (76, [171.3, 516.3, 285.8, 555.6], 27),
}


def end_view(model):
    shape, size = model[2], int(model[3:5])
    own = (shape, size) if (shape, size) in END_VIEWS else (shape, 27)
    return END_VIEWS[own]


def drawn_block_spec(model):
    """Calibrate reused artwork from its own printed row, never the target row."""
    size = end_view(model)[2]
    suffix = 'CA' if model[2] == 'H' else 'CC'
    return BLOCKS[f'WE{model[2]}{size}{suffix}']


DRAWINGS = {
    size: dict(RAIL_DRAWING, size_mm=(float(spec['WR']), float(spec['HR'])), origin_mm=(0, float(spec['HR']) / 2))
    for size, spec in BOTTOM.items()
}
DRAWINGS.update({
    model: dict(url=URL, page=end_view(model)[0], clip=end_view(model)[1], stroke_pt=.415,
                size_mm=tuple(float(drawn_block_spec(model)[key]) for key in ('W', 'H')),
                origin_mm=(0, float(drawn_block_spec(model)['H']) / 2))
    for model, spec in BLOCKS.items()
})


# Visible R-rail portions inside the square-block end elevations. The block
# occludes the bearing interface; these clips are diagnostic, not full sections.
# Stroke widths and clips checked against the single-page p.73 vector extract.
R_RAIL_VIEWS = {
    17: [221, 164.9, 268.5, 178.6],
    21: [224, 353.3, 270.6, 367.4],
    27: [208.3, 568.7, 269.5, 590.5],
}


def top_rail_drawing(size):
    drawn_size = size if size in R_RAIL_VIEWS else 27
    row = BLOCKS[f'WEH{drawn_size}CA']
    return dict(url=URL, page=75, clip=R_RAIL_VIEWS[drawn_size], stroke_pt=.415,
                size_mm=(float(row['WR']), float(row['HR'])),
                origin_mm=(0, float(row['HR']) / 2))


def model_of(part):
    return f"WE{part.fields['shape']}{part.size}C{part.fields['mount']}"


def drawing(code):
    part = parse(code)
    if part.kind == 'rail':
        if part.fields['rail_mount'] == 'R':
            return dict(top_rail_drawing(part.size), borrowed_drawing=(dict(vendor='HIWIN', drawn='size 27 rail', requested=f'size {part.size} rail', page=73) if part.size not in R_RAIL_VIEWS else None), plane='y', at=0, pad=.1,
                        source_html='HIWIN G99TE24-2410 (2024), printed p.73; '
                        'visible rail portions in block end view; bearing interface occluded')
        # The end face precedes the first mounting station and has no hole voids.
        return dict(DRAWINGS[part.size], plane='y', at=0, pad=.1,
                    source_html='HIWIN G99TE24-2410 (2024), printed p.75; generic schematic end view, size not designated')
    model = model_of(part)
    center = 0 if part.kind == 'block' else part.length / (2 * int(part.fields['count']))
    page = BLOCKS[model]['page']
    # The proof runner reads edges of the first body (Block); it does not
    # intersect a solid at an arbitrary plane. Use its existing front face,
    # whose position follows the printed steel body length L1.
    front = center - float(BLOCKS[model]['L1']) / 2
    return dict(DRAWINGS[model], borrowed_drawing=(dict(vendor='HIWIN', drawn=f'WE{model[2]}{end_view(model)[2]}', requested=f'WE{model[2]}{part.size}', page=end_view(model)[0]-2) if end_view(model)[2] != part.size else None), plane='y', at=front, pad=.1,
                source_html=f'HIWIN G99TE24-2410 (2024), printed p.{page}; schematic end view')


def outline(code, pdf, spec):
    """Map the drawing's (X,Z) axes to the Y-section's (Z,X) axes.

    The block end views also show the rail. The section compared is the block
    alone, so lines wholly below the block underside (the rail's) are dropped.
    """
    from runtime.proof import drawing as dr
    part = parse(code)
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'])
    # Keep the underside despite schematic drift below printed H1. One stroke
    # was too narrow for the p.73 line and silently removed the whole edge.
    floor = None if part.kind == 'rail' else float(drawn_block_spec(model_of(part))['H1']) - 2 * result.get('stroke_mm', 0)

    def swap(point):
        return (point[1], point[0])

    def segments(items):
        return [[kind, [swap(p) for p in points]] for kind, points in items
                if floor is None or max(p[1] for p in points) >= floor]
    result['segments'] = segments(result['segments'])
    result['all_paths_mm'] = [[op, width, segments(items)]
                              for op, width, items in result['all_paths_mm']]
    result['raster_clip_mm'] = result['clip_mm']
    result['raster_transform'] = [0, -1, -1, 0, 0, 0]
    result['clip_mm'] = [swap(p) for p in result['clip_mm']]
    return result


def dimensions(code, props, drw):
    part = parse(code)
    u0, u1, v0, v1 = props['bbox']
    if part.kind == 'rail':
        page, values = part.spec['page'], [('WR', float(part.spec['WR']), v1 - v0), ('HR', float(part.spec['HR']), u1 - u0)]
    else:
        page = part.spec['page']
        values = [('W', float(part.spec['W']), v1 - v0), ('H', float(part.spec['H']), u1),
                  ('H1', float(part.spec['H1']), u0)]
    return [dict(item=label, tier=1, printed=printed, drawing=None, ours=value, tol=.005,
                 note=f'S1 printed p.{page}; label takes precedence over schematic artwork')
            for label, printed, value in values]


def independent(code, props, build):
    # No invented numeric mass measurement: the built-model checker records
    # the printed masses as GAP until a material density has a public citation.
    return []


def notes(code, props, drw):
    part = parse(code)
    rail = part.kind == 'rail'
    top_rail = rail and part.fields['rail_mount'] == 'R'
    spec = top_rail_drawing(part.size) if top_rail else DRAWINGS[part.size if rail else model_of(part)]
    result = []
    if 'scale_x_vs_y' in drw:
        half = drw['stroke_mm'] / 2
        result.append(f"Schematic end view: X/Y scale ratio {drw['scale_x_vs_y']:.6f} between the two printed "
                      f"dimensions {spec['size_mm'][0]:g} and {spec['size_mm'][1]:g} mm; the overlay keeps the mean "
                      f"isotropic scale {drw['pt_per_mm']:.6f} pt/mm. Half-stroke uncertainty +/-{half:.6f} mm.")
    else:
        result.append('Schematic end view: the X/Y ratio and half-stroke uncertainty are reported once the drawing is read.')
    result.append('Rail profile is measured from the generic p.75 vector view, calibrated to size 27 WR/HR and scaled for other sizes. No designated size is printed for that view; this is schematic appearance, not a drawing-match claim.')
    if top_rail:
        drawn_size = part.size if part.size in R_RAIL_VIEWS else 27
        result.append(f'DECLARED GAP: p.73 size {drawn_size} visible rail portions retain their own '
                      'printed WR and HR calibration. The block occludes the bearing interface; '
                      'block edges inside the clip are retained. This is not a complete rail section '
                      'or evidence for sizes without their own view. Do not derive geometry from it.')
    if rail:
        if not top_rail:
            result.append('DECLARED GAP: p.75 supplies one generic rail end view without a designated size. '
                      'The requested row supplies WR and HR for a diagnostic calibration only; '
                      'this is not an independently established drawing scale or evidence for this size. '
                      'Do not derive geometry from this calibration. A near-unity X/Y ratio does not '
                      'identify which size the schematic depicts.')
        result += ['Rail grooves and underside relief follow the sampled p.75 vector profile; internal raceways and exact rounds are not guaranteed. '
                   'This overlay is diagnostic and establishes no drawing-match claim.',
                   f"DECLARED GAP: printed rail mass {part.spec['rail_kg_m']} kg/m (S1 p.{part.spec['page']}); "
                   'no cited material density, so no mass calculation or pass is supplied.',
                   'Hidden thread paths are excluded from the outer end-section comparison. '
                   'Mounting holes have nominal cylindrical envelopes; thread helices are omitted.']
    else:
        if part.fields['shape'] == 'W':
            result.append('T1 sets the flat flange underside at H-T1 (17 mm for WEW27); the inner shoulder slopes to Z=5.477764 and blends through the drawn cubic. This is drawn-only geometry, not a displaced printed dimension or a not-to-scale exemption. Other sizes use a scaled approximation. End-cap lines remain in the comparison. Shoulder holes continue through the added steel.')
        drawn = end_view(model_of(part))[2]
        if drawn != part.size:
            result.append(f'DECLARED GAP: the catalog prints no end view of this size; the size {drawn} artwork '
                          'retains its own printed W and H calibration. It is not evidence for the requested size; '
                          'differences are expected.')
        if model_of(part) == 'WEH27CA':
            result.append('Printed H = 27 mm sets the top mounting lands, not the shallow top reliefs. '
                          'With the rail-base datum included, the p.73 vectors place the lands at 27.00006 mm '
                          'and the relief floors at 26.50014 mm. The relief depth is measured, not printed; '
                          'the former 0.630 mm residual included a clipped registration datum. '
                          'This is neither a source conflict nor evidence that the drawing is not to scale here.')
        result.append('Size 27 lower corner bevels follow the p.73-74 vectors (S2 data/corners.csv); printed H1 is preserved. Square upper corner bevels follow the measured 0.5 mm p.73 endpoints. Small rounds and the flange shoulder transitions remain unmodeled; their residuals remain visible, not excluded.')
        result += ['Rail lines below the block underside are removed: the compared section is the block alone.',
                   'DECLARED GAP: the sculpted outline, raceway profile and rounds are not modeled. '
                   'This overlay is diagnostic and establishes no drawing-match claim.',
                   f"DECLARED GAP: printed block mass {part.spec['block_kg']} kg; no cited material density, "
                   'so no mass calculation or pass is supplied.',
                   'Flange lower body and end cap width follow the square block of the same size (approximate); '
                   'the p.74 views of sizes 17 and 27 measure 49.4 and 61.4 mm against 50 and 62 mm.']
    return result
