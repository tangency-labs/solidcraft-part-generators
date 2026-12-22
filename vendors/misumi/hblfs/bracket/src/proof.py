"""US vector view locations and independent built-casting proof rows."""
from .bracket import catalogue, DATA, read
from .check import DENSITY

DRAWINGS = {
    '6': {'url': 'https://us.misumi-ec.com/pdf/fa/2019/2019_US_2734.pdf',
          'page': 0, 'clip': [1027, 114, 1056, 143], 'stroke_pt': .491,
          'size_mm': (28, 28), 'origin_mm': (-14, 14)},
    '8': {'url': 'https://us.misumi-ec.com/pdf/fa/2019/2019_US_2776.pdf',
          'page': 0, 'clip': [1007, 322, 1046, 360], 'stroke_pt': .567,
          'size_mm': (43, 43), 'origin_mm': (-21.5, 21.5)},
}
# The isometric views require projection of all built edges, rather than the
# section-face comparison used by tools/proof. See overlays.write_views.
ISOMETRIC = {
    '6': dict(url=DRAWINGS['6']['url'], page=0, clip=[933, 105, 970, 147], stroke_pt=.469),
    '8': dict(url=DRAWINGS['8']['url'], page=0, clip=[894, 320, 944, 386], stroke_pt=.567),
}


def drawing(code):
    part = catalogue(code)
    return dict(DRAWINGS[part.size], plane='x', at=0, pad=.1,
                source_html='MISUMI 2019 US p.'+('2735' if part.size == '6' else '2777'))


def dimensions(code, props, drw):
    part = catalogue(code)
    u0, u1, v0, v1 = props['bbox']
    return [dict(item=name, tier=1, printed=float(part.spec['leg']), drawing=None,
                 ours=value, tol=.005, note='Printed leg; section at outer rib, without transverse tabs')
            for name, value in [('Base leg', -u0), ('Upright leg', v1)]]


def independent(code, props, build):
    part = catalogue(code)
    volume = build['measure']['bodies'][0]['volume_mm3']
    mass = float(part.spec['mass_g'])
    return [dict(item='Mass, g', published=mass, ours=volume*DENSITY/1000,
                 tol_pct=(.5+.03*mass)/mass*100, gap='The modeled casting omits the unmodeled backside reliefs, so it is expected heavier; no underside or transverse drawing on the US page. No density fitting.',
                 how='SolidCraft casting volume x JIS H 5302 ADC12 reference 2.70 g/cm3; rounding 0.5 g plus casting variation 3%. No density fitting.')]


def notes(code, props, drw):
    part = catalogue(code)
    casting = next(r for r in read(DATA/'casting.csv') if r['key'] == part.size)
    return [f'Drawn-only ribs, tabs and curved boundary. Side scales {casting["scale_x"]} and {casting["scale_y"]} pt/mm; half-stroke uncertainty {casting["uncertainty"]} mm. No back-solving. Rib {casting["rib"]} mm, measured from the isometric view, uncertainty {casting["rib_uncertainty"]} mm; the side view cannot show it.',
            'Optional M5 cover taps at 12 from heel are not modeled: depth and pitch are not printed. Set accessories are metadata.',
            'Outer-rib comparison selects only the solid casting perimeter, excluding tabs, the optional M5 circle and hidden lines. Backside reliefs: not modeled (no drawing on the US page). Mass is a declared gap: the casting omits these reliefs and is expected heavier. HBLFS6 outer diagonal uses a separate drawn intercept, not the printed plate thickness; new CI geometry validation is pending.']


def outline(code, pdf, spec):
    """Compare the outer rib with the single solid casting perimeter.

    The side view also contains four tab paths and the optional M5 circle at
    the same stroke width. Those are different features, not this section.
    The perimeter is uniquely the path spanning both printed legs. Hidden
    paths use the thinner stroke. Keep the actual outline width for the rule.
    """
    from runtime.proof import drawing as dr
    from runtime.proof.pdfvec import page_paths, in_clip

    paths = page_paths(str(pdf), spec['page'])
    candidates = [p for p in paths if p['op'] in ('stroke', 'fillstroke')
                  and in_clip(p, spec['clip'])
                  and abs(p['width'] - spec['stroke_pt']) < .002]
    def span(path):
        points = [q for item in path['items'] for q in item[1:]]
        return ((max(q[0] for q in points)-min(q[0] for q in points)) *
                (max(q[1] for q in points)-min(q[1] for q in points)))
    perimeter = max(candidates, key=span)
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'], paths=[perimeter])
