"""Independent p.447 fit checks and explicit outstanding dimension inventory.

No design tables are read. Flange envelopes, mounting geometry and end details
are not yet modeled; their printed values remain visible as runtime GAP rows.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders
from .flange import catalogue

# Empty shape-specific cells are inapplicable, not missing dimensions.
DIMENSIONS = {
    'flange_d_mm': 'H flange diameter',
    'flange_t_mm': 'T flange thickness',
    'counterbore_depth_mm': 't counterbore depth',
    'hole_d_mm': 'd1 mounting clearance diameter',
    'counterbore_d_mm': 'd2 counterbore diameter',
    'pcd_mm': 'P.C.D. mounting circle',
    'square_width_mm': 'W square flange width',
    'flat_spacing_mm': 'F compact flat spacing',
    'compact_height_mm': 'A compact flange height',
    'hole_count': 'mounting hole count',
}


def evaluate(code, measurement, faces):
    """Check L/d/D from measured geometry; declare unfinished flange checks.

    Only two distinct concentric axial cylinders establish d and D. Off-axis
    mounting holes must never stand in for a missing bore or barrel surface.
    """
    spec = catalogue(code)
    source = spec['source'] + ' 2019 US p.' + spec['page']
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed bushing', 1,
            len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    bounds = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    low, high = bounds.get('min'), bounds.get('max')
    length = high[0] - low[0] if low and high else None

    def fitted(label, nominal, prefix, actual):
        lo = nominal + float(spec[prefix + '_lower_mm'])
        hi = nominal + float(spec[prefix + '_upper_mm'])
        rows.num(label, (lo + hi)/2, actual, (hi - lo)/2, source,
                 f'Printed limits {lo:g} to {hi:g} mm.')

    fitted('L overall length', float(spec['length_mm']), 'length', length)
    axial = [c for c in hole_cylinders(faces)
             if abs(c['axis'][0]) > .999
             and math.hypot(c['origin'][1], c['origin'][2]) <= .005]
    radii = sorted({c['radius'] for c in axial})
    # Flange perimeter arcs may add larger coaxial surfaces. The barrel and
    # bore remain the two smallest; the printed fit intervals reject a flange
    # surface substituted for a missing barrel or bore.
    rows.at_least('concentric axial surface count', 2, len(radii), source)
    bore = 2*radii[0] if len(radii) >= 2 else None
    outer = 2*radii[1] if len(radii) >= 2 else None
    fitted('d G6 bore diameter' if spec['type'] in ('MPTP', 'MPTNP') else 'd F7 bore diameter', float(spec['size']), 'bore', bore)
    fitted('D barrel diameter', float(spec['outer_mm']), 'outer', outer)
    for field, label in DIMENSIONS.items():
        if not spec[field]:
            continue
        printed = spec[field]
        if field == 'flange_t_mm':
            printed = (f"{float(spec[field])+float(spec['flange_t_lower_mm']):g} to "
                       f"{float(spec[field])+float(spec['flange_t_upper_mm']):g}")
        rows.rows.append((GAP, label, printed, '-', '', source,
                          'Printed dimension; flange geometry and independent measurement not implemented.'))
    return rows
