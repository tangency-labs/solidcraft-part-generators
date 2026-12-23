"""Rail end-face and block front-view diagnostic overlays from the catalog vectors.

PDF imports stay inside outline(), so code and spec tests need no pypdf.
"""
import math

from .catalogue import parse, RAILS, _HGH, _HGL, _HGW

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Printed p.43; tools/proof strokes: outer edges 0.5 pt, hidden lines 0.2 pt.
# One shared schematic, scaled separately to each printed WR and HR pair.
DRAWINGS = {
    size: dict(url=URL, page=45, clip=[115, 255, 167, 305], stroke_pt=.5,
               size_mm=(r['WR'], r['HR']), origin_mm=(0, r['HR']/2))
    for size, r in RAILS.items()
}


# Front views of the block tables, printed pp.38-42. Widths 0.25 pt are
# dimension and hidden lines; 0.5 pt is the visible outline. The clip ends at
# the block's bottom face, so the rail below H1 is left out. Each view is drawn
# to scale for size 25 (x/y ratio 1.000 there); other sizes reuse the schematic.
VIEWS = {  # family and mount: PDF page index, clip, printed table
    'HGHA': (40, [104, 282, 180, 334.2], 'printed p.38, table (1)'),
    'HGLA': (41, [130, 288, 208, 333.9], 'printed p.39, table (2)'),
    'HGWA': (42, [80, 281, 182, 326.2], 'printed p.40, table (3)'),
    'HGWB': (43, [100, 281, 212, 326.7], 'printed p.41, table (4)'),
    'HGWC': (44, [80, 291, 182, 337.1], 'printed p.42, table (5)'),
}


def _block_specs():
    out = {}
    for series, table in (('HGH', _HGH), ('HGL', _HGL), ('HGW', _HGW)):
        for size, r in table.items():
            for mount in ('ABC' if series == 'HGW' else 'A'):
                page, clip, where = VIEWS[series+mount]
                H, H1, W = r[0], r[1], r[3]
                out[series+size+mount] = dict(
                    url=URL, page=page, clip=clip, stroke_pt=.5,
                    size_mm=(W, H-H1), origin_mm=(0, (H+H1)/2),
                    source_html='HIWIN G99TE24-2410 '+where)
    return out


BLOCK_DRAWINGS = _block_specs()


def drawing(code):
    part = parse(code)
    if part.kind == 'block':
        borrowed = (dict(vendor='HIWIN', drawn=part.series+'25',
                         requested=part.series+part.size,
                         page=VIEWS[part.series+part.mount][0]-2)
                    if part.size != '25' else None)
        return dict(BLOCK_DRAWINGS[part.series+part.size+part.mount], plane='x',
                    at=-part.block['L1']/2, pad=.1, borrowed_drawing=borrowed)
    return dict(DRAWINGS[part.size], plane='x', at=0, pad=.1,
                borrowed_drawing=(dict(vendor='HIWIN', drawn='HGR25',
                                       requested='HGR'+part.size, page=43)
                                  if part.size != '25' else None),
                source_html='HIWIN G99TE24-2410 printed p.43, table (6)')


def rail_paths(paths, clip, stroke_pt):
    """Only visible rail strokes fully inside the end-view crop.

    The solid base includes the line across the bottom-mount hole: the thin
    hidden hole sides are excluded, but that base segment must remain.
    """
    return [p for p in paths if p['op'] in ('stroke', 'fillstroke')
            and abs(p['width'] - stroke_pt) <= .01
            and all(clip[0] <= q[0] <= clip[2] and clip[1] <= q[1] <= clip[3]
                    for item in p['items'] for q in item[1:])]


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    from runtime.proof.pdfvec import page_paths
    paths = None if parse(code).kind == 'block' else rail_paths(
        page_paths(str(pdf), spec['page']), spec['clip'], spec['stroke_pt'])
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'], paths=paths)
    # The block views look from the grease nipple end (-X), a section on an X plane from +X.
    return dr.mirrored(result) if parse(code).kind == 'block' else result


def dimensions(code, props, drw):
    part = parse(code)
    y0, y1, z0, z1 = props['bbox']
    if part.kind == 'block':
        return [dict(item=label, tier=1, printed=expected, drawing=None,
                     ours=value, tol=.005, note='Printed block envelope; raceways omitted')
                for label, expected, value in [('W', part.block['W'], y1-y0),
                                               ('H-H1', part.block['H']-part.block['H1'], z1-z0)]]
    return [dict(item=label, tier=1, printed=part.rail[label], drawing=None,
                 ours=value, tol=.005, note='Printed rail envelope; drawn-only profile')
            for label, value in [('WR', y1-y0), ('HR', z1-z0)]]


def independent(code, props, build):
    from runtime.table import read_csv
    from .catalogue import DATA
    part = parse(code)
    rows = []
    if part.kind != 'rail':
        key = part.series+part.size+part.load+part.mount
        row = next(r for r in read_csv(DATA/'block-details.csv') if r['key'] == key)
        rows.append(dict(item='Block mass kg', published=float(row['mass_kg']),
                         ours=None, tol_pct=0,
                         gap='Balls, seals, end caps and complete bearing internals omitted; no cited density.',
                         how=row['source']+' '+row['page']+'; no density fitting'))
    if part.kind != 'block':
        key = 'HGR'+part.size+part.rail_mount
        row = next(r for r in read_csv(DATA/'rail-masses.csv') if r['key'] == key)
        rows.append(dict(item='Rail mass kg/m', published=float(row['mass_kg_m']),
                         ours=None, tol_pct=0,
                         gap='Drawn-only rail profile; no cited density.',
                         how=row['source']+' '+row['page']+'; no density fitting'))
    return rows


def calibration_note(drw):
    """Report measured scales without inventing a successful calibration.

    The shared outline reader preserves an isotropic overlay. Recover each
    source-axis scale from its mean and ratio; do not stretch the artwork to
    make a schematic agree with printed dimensions.
    """
    keys = ('pt_per_mm', 'scale_x_vs_y', 'stroke_mm')
    values = [drw.get(key) for key in keys]
    if any(not isinstance(v, (int, float)) or isinstance(v, bool)
           or not math.isfinite(v) or v <= 0 for v in values):
        return 'GAP: source scale and half-stroke uncertainty are unavailable; no drawing calibration is claimed.'
    mean, ratio, stroke = values
    sy = 2 * mean / (1 + ratio)
    sx = ratio * sy
    # stroke_mm uses the mean scale in runtime.proof.drawing.
    stroke_pt = stroke * mean
    return (f'Two-axis scale ratio x/y: {ratio:.6f}; source scales x/y: '
            f'{sx:.6f}/{sy:.6f} pt/mm; half-stroke uncertainty x/y: '
            f'{stroke_pt/(2*sx):.6f}/{stroke_pt/(2*sy):.6f} mm. '
            'The overlay retains one isotropic scale; schematic distortion is not corrected. '
            'No back-solving or tuning.')


def notes(code, props, drw):
    part = parse(code)
    if part.kind == 'block':
        return [
            'Diagnostic front view, '+BLOCK_DRAWINGS[part.series+part.size+part.mount]['source_html']
            + ', at the first steel block face. The channel offsets the drawn rail by 0.3 mm (drawn, not printed); the flange underside follows the drawn slope. Steel corners and top recesses follow measured vectors; end-cap detail remains simplified.',
            calibration_note(drw),
            'Drawn-only values from the size 25 views, scaled for other sizes as appearance, approximate: '
            'side step depth into the face, flange block body width, end-cap width and screw clearance diameter.',
            'Square steel corners and top recesses use p.38 size-25 vectors; corners and depth scale by W, recess positions by B. Printed envelopes and mounting lands remain exact; residual outline differences remain diagnostic. Seal, grease nipple and end-cap lines are catalog lines not modeled (source to ours). No mass agreement is established.'
        ]
    return [
        'Diagnostic rail end-face comparison at x=0, before the first mounting hole. The rail includes measured raceways, waist, corners and base relief.',
        'Printed p.43 depicts size 25; other sizes scale its outline by WR and HR. '+calibration_note(drw),
        'Top-mounted rails use the same external profile schematic; hidden bottom-mount thread lines are excluded by stroke width. No hole comparison is claimed by this section.',
        'Rail outline is drawn-only, appearance approximate; reading accuracy is 0.1174 mm at size 25.',
        'GAP: block balls, seals and end caps are omitted; envelope volumes cannot establish catalog masses.'
    ]
