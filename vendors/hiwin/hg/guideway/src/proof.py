"""Rail end-face diagnostic overlays from the catalog vector schematic.

PDF imports stay inside outline(), so code and spec tests need no pypdf.
"""
from .catalogue import parse, RAILS, _HGW

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Printed p.43; tools/proof strokes: outer edges 0.5 pt, hidden lines 0.2 pt.
# One shared schematic, scaled separately to each printed WR and HR pair.
DRAWINGS = {
    size: dict(url=URL, page=45, clip=[115, 255, 167, 305], stroke_pt=.5,
               size_mm=(r['WR'], r['HR']), origin_mm=(0, r['HR']/2))
    for size, r in RAILS.items()
}


# Printed p.40 table (3), HGW-CA/HA front view. Clip excludes the rail
# below H1. Widths 0.25 pt are dimension lines; 0.5 pt is the visible outline.
# Reused schematic: independent W and H-H1 scales remain diagnostic only.
BLOCK_DRAWINGS = {
    size: dict(url=URL, page=42, clip=[84, 284, 180, 326], stroke_pt=.5,
               size_mm=(r[3], r[0]-r[1]), origin_mm=(0, (r[0]+r[1])/2))
    for size, r in _HGW.items()
}


def drawing(code):
    part = parse(code)
    if part.kind == 'block':
        if part.series != 'HGW' or part.mount != 'A':
            raise ValueError('GAP: this block front-view vector path selection is not established')
        return dict(BLOCK_DRAWINGS[part.size], plane='x',
                    at=-part.block['L1']/2, pad=.1,
                    source_html='HIWIN G99TE24-2410 printed p.40, table (3)')
    return dict(DRAWINGS[part.size], plane='x', at=0, pad=.1,
                source_html='HIWIN G99TE24-2410 printed p.43, table (6)')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'])


def dimensions(code, props, drw):
    part = parse(code)
    y0, y1, z0, z1 = props['bbox']
    if part.kind == 'block':
        return [dict(item=label, tier=1, printed=expected, drawing=None,
                     ours=value, tol=.005, note='Printed block envelope; flange and raceways omitted')
                for label, expected, value in [('W', part.block['W'], y1-y0),
                                               ('H-H1', part.block['H']-part.block['H1'], z1-z0)]]
    return [dict(item=label, tier=1, printed=part.rail[label], drawing=None,
                 ours=value, tol=.005, note='Printed rail envelope; raceways omitted')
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
                         gap='Balls, seals, end caps and complete flange/raceway geometry omitted; no cited density.',
                         how=row['source']+' '+row['page']+'; no density fitting'))
    if part.kind != 'block':
        key = 'HGR'+part.size+part.rail_mount
        row = next(r for r in read_csv(DATA/'rail-masses.csv') if r['key'] == key)
        rows.append(dict(item='Rail mass kg/m', published=float(row['mass_kg_m']),
                         ours=None, tol_pct=0,
                         gap='Rail raceways omitted; envelope volume is not the catalog section; no cited density.',
                         how=row['source']+' '+row['page']+'; no density fitting'))
    return rows


def notes(code, props, drw):
    part = parse(code)
    if part.kind == 'block':
        return [
            'Diagnostic HGW-CA/HA front view, printed p.40 table (3), at the first steel block face. Flange steps and raceways are not modeled.',
            'Two-axis W/(H-H1) scale ratio x/y: '
            f"{drw.get('scale_x_vs_y', 1):.6f}; half-stroke uncertainty: {drw.get('stroke_mm', 0)/2:.6f} mm. No back-solving or tuning.",
            'GAP: diagnostic outline only; the simplified envelope cannot match the complete block outline or establish mass. Other block families and mounting types still need overlays.'
        ]
    return [
        'Diagnostic rail end-face comparison at x=0, before the first mounting hole. The rail body is currently an envelope; the drawn raceways are not modeled.',
        'Printed p.43 reuses one schematic for all sizes. Two-axis scale ratio x/y: '
        f"{drw.get('scale_x_vs_y', 1):.6f}; half-stroke uncertainty: {drw.get('stroke_mm', 0)/2:.6f} mm. No back-solving or tuning.",
        'Top-mounted rails use the same external profile schematic; hidden bottom-mount thread lines are excluded by stroke width. No hole comparison claimed by this section.',
        'GAP: block overlays and complete flange/raceway geometry remain unverified.',
        'GAP: block balls, seals and end caps and rail raceways are omitted; envelope volumes cannot establish catalog masses.'
    ]
