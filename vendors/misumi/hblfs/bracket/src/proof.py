"""US vector view locations and independent built-casting proof rows."""
from .bracket import catalogue, DATA, read
from .check import DENSITY

DRAWINGS = {
    '6': {'url': 'https://us.misumi-ec.com/pdf/fa/2019/2019_US_2734.pdf',
          'page': 0, 'clip': [1027, 114, 1056, 143], 'stroke_pt': .491,
          'size_mm': (28.7, 28.7), 'origin_mm': (-13.65, 13.65)},
    '8': {'url': 'https://us.misumi-ec.com/pdf/fa/2019/2019_US_2776.pdf',
          'page': 0, 'clip': [1007, 322, 1046, 360], 'stroke_pt': .567,
          'size_mm': (45, 45), 'origin_mm': (-20.5, 20.5)},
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
                 tol_pct=(.5+.03*mass)/mass*100,
                 how='SolidCraft casting volume x JIS H 5302 ADC12 reference 2.70 g/cm3; rounding 0.5 g plus casting variation 3%. No density fitting.')]


def notes(code, props, drw):
    part = catalogue(code)
    casting = next(r for r in read(DATA/'casting.csv') if r['key'] == part.size)
    return [f'Drawn-only ribs, tabs and curved boundary. Side scales {casting["scale_x"]} and {casting["scale_y"]} pt/mm; half-stroke uncertainty {casting["uncertainty"]} mm. No back-solving.',
            'Optional M5 cover taps at 12 from heel are not modelled: depth and pitch are not printed. Set accessories are metadata.',
            'Outer-rib section omits transverse locating tabs; use both full-edge projections for review. SolidCraft build, insertion and drawing match have not been validated in this lane.']
