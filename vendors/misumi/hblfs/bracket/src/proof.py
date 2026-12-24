"""US vector view locations and independent built-casting proof rows."""
from .bracket import catalogue, DATA, read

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
    return []          # the page prints a mass, but no vendor page gives a density to compare it with


def notes(code, props, drw):
    part = catalogue(code)
    casting = next(r for r in read(DATA/'casting.csv') if r['key'] == part.size)
    return [f'Drawn-only ribs, tabs and curved boundary. Side scales {casting["scale_x"]} and {casting["scale_y"]} pt/mm; half-stroke uncertainty {casting["uncertainty"]} mm. No back-solving. Rib {casting["rib"]} mm, measured from the isometric view, uncertainty {casting["rib_uncertainty"]} mm; the side view cannot show it.',
            'Option C: M5 cover taps at 12 from heel go through each side wall, as drawn; no depth is printed. Pitch and bore are not printed: coarse M5, bore approximate. Set accessories are metadata.',
            'Outer-rib comparison selects only the solid casting perimeter, excluding tabs, the optional M5 circle and hidden lines. Backside reliefs: not modeled (drawn with hidden lines, no size printed). The printed mass is not compared: no vendor page gives a density for it. HBLFS6 outer diagonal uses a separate drawn intercept, not the printed plate thickness.']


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
