"""Diagnostic end-section overlays for the p.75 bottom-mounted rails.

The catalog reuses one schematic end view for five sizes. Keep its isotropic
scale: stretching the artwork independently in X and Y would hide distortion.
PDF dependencies are loaded by the proof runner, never by these hooks.
"""
from .catalogue import BOTTOM, parse

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Printed p.75 is PDF page 78 (zero-based index 77) in the complete catalog.
# tools/proof strokes on the supplied single-page extract, page 0:
# 0.5 pt, 38 paths/38 segments, bbox 124.2499,181.8524,217.4371,215.1338.
# The thinner 0.3 pt paths are hidden thread lines and are excluded.
DRAWINGS = {
    size: dict(url=URL, page=77, clip=[123, 181, 218, 216], stroke_pt=.5,
               size_mm=(float(spec['WR']), float(spec['HR'])),
               origin_mm=(0, float(spec['HR']) / 2))
    for size, spec in BOTTOM.items()
}


def drawing(code):
    part = parse(code)
    if part.kind != 'rail' or part.fields['rail_mount'] != 'T':
        raise ValueError('End-section proof currently covers p.75 bottom-mounted T rails only')
    # The end face precedes the first mounting station and has no hole voids.
    return dict(DRAWINGS[part.size], plane='y', at=0, pad=.1,
                source_html='HIWIN G99TE24-2410 (2024), printed p.75; schematic end view')


def outline(code, pdf, spec):
    """Map the drawing's (X,Z) axes to the Y-section's (Z,X) axes."""
    from runtime.proof import drawing as dr
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'])
    def swap(point):
        return (point[1], point[0])
    def segments(items):
        return [[kind, [swap(p) for p in points]] for kind, points in items]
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
    return [dict(item=label, tier=1, printed=float(part.spec[label]),
                 drawing=None, ours=value, tol=.005,
                 note='S1 printed p.75; label takes precedence over schematic artwork')
            for label, value in [('WR', v1 - v0), ('HR', u1 - u0)]]


def independent(code, props, build):
    # No invented numeric mass measurement: the built-model checker records
    # the printed mass as GAP until a material density has a public citation.
    return []


def notes(code, props, drw):
    part = parse(code)
    width, height = DRAWINGS[part.size]['size_mm']
    sx, sy = (217.4371 - 124.2499) / width, (215.1338 - 181.8524) / height
    uncertainty = .25 / ((sx + sy) / 2)
    return [
        f'S1 printed p.75 schematic end view: X scale {sx:.6f} pt/mm; '
        f'Y scale {sy:.6f} pt/mm; X/Y ratio {sx / sy:.6f}. '
        'Two printed dimensions WR and HR establish the separate scales; '
        'the overlay retains their mean isotropic scale.',
        f'Half-stroke uncertainty at the mean scale is +/-{uncertainty:.6f} mm '
        '(0.5 pt outline). No drawn-only dimension was back-solved.',
        'The end view is shared schematic artwork, not five independently scaled drawings. '
        'Printed labels win. Scale distortion alone is not a source conflict.',
        'DECLARED GAP: raceways, underside relief and rounds are not yet modeled. '
        'This overlay is diagnostic and establishes no drawing-match claim.',
        f"DECLARED GAP: printed rail mass {part.spec['rail_kg_m']} kg/m (S1 p.75); "
        'no cited material density, so no mass calculation or pass is supplied.',
        'Hidden thread paths (0.3 pt) are excluded from the outer end-section comparison. '
        'Mounting holes have nominal cylindrical envelopes; thread helices are omitted.',
    ]
