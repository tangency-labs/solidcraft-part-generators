"""Independent model measurements; omitted labels remain GAPs."""
from runtime.check import GAP, Rows, run_measure, hole_cylinders
from .guideway import BLOCKS, RAILS

def declared_gap(rows, name, expected, source, reason):
    # An unimplemented probe has no measurement. Keep it visible without
    # passing a fabricated measurement to Rows.gap (which rejects None).
    rows.rows.append((GAP, name, f'{expected:.4g}', '-', '', source,
                      'DECLARED GAP: ' + reason))


def evaluate(part, measurement, faces=None, depths=()):
    rows = Rows()
    spec = BLOCKS[part.model]
    source = f"{spec['source']}, G99TE24-2410 (2024), printed p.{spec['page']}"
    bodies = measurement.get('bodies', [])
    bbox = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    low, high = bbox.get('min'), bbox.get('max')
    rows.true("single measured body", len(bodies) == 1 and bool(low) and bool(high), source)
    rows.true('closed measured body', len(bodies) == 1 and bodies[0].get('closed') is True, source)
    measured = {}
    if low and high:
        measured = dict(zip(('L', 'W', 'body_height'), [b-a for a,b in zip(low, high)]))
        measured.update(H=high[2], H1=low[2])
    square = bool(spec.get('tap_depth'))
    if square:
        holes = [h for h in hole_cylinders(faces or []) if abs(h['axis'][2]) > .999]
        rows.eq('six nominal mounting holes', 6, len(holes), source)
        # Pair by spatial order; the expected centres come from the catalogue,
        # never from the recipe's configuration table.
        holes.sort(key=lambda h: (h['origin'][0], h['origin'][1]))
        expected_centres = [(x, y)
                            for x in ((float(spec['L'])-float(spec['C']))/2,
                                      (float(spec['L'])+float(spec['C']))/2)
                            for y in (-float(spec['B'])/2, 0, float(spec['B'])/2)]
        for index, (x, y) in enumerate(expected_centres):
            hole = holes[index] if index < len(holes) else None
            rows.num(f'nominal_M hole {index+1}', float(spec['nominal_M']),
                     2*hole['radius'] if hole else None, .005, source)
            for axis, expected in enumerate((x, y)):
                rows.num(f'hole {index+1} centre {axis}', expected,
                         hole['origin'][axis] if hole else None, .005, source)
        for label, axis, a, b in [('B', 1, 0, 2), ('C', 0, 0, 3)]:
            actual = abs(holes[b]['origin'][axis]-holes[a]['origin'][axis]) if len(holes) == 6 else None
            rows.num(label, float(spec[label]), actual, .005, source)
        for index in range(6):
            rows.num(f'tap_depth hole {index+1}', float(spec['tap_depth']),
                     depths[index] if index < len(depths) else None, .005, source)
        for index, hole in enumerate(holes):
            # The edge offset B1 is a labelled dimension, independently read
            # from the outer side plane and the adjacent bore axis.
            y = hole['origin'][1]
            if index % 3 == 1:
                continue  # Centre-row holes do not carry the B1 edge dimension.
            actual = min(abs(y-low[1]), abs(high[1]-y)) if low and high else None
            rows.num(f'B1 hole {index+1}', float(spec['B1']), actual, .005, source)
    for key in ('H' ,'H1','N','W','B','B1','K2','G','nominal_M','tap_depth','T','H2','H3','C','L1','L','K1','C1','T1'):
        if not spec.get(key):
            continue
        if square and key in ('B', 'C', 'nominal_M', 'B1', 'tap_depth'):
            continue
        if key in ('L', 'W', 'H', 'H1'):
            rows.num(key, float(spec[key]), measured.get(key), .005, source)
        else:
            declared_gap(rows, key, float(spec[key]), source, 'Not independently measured; incomplete envelope design')
    declared_gap(rows, 'block mass kg', float(spec['block_kg']), source, 'No catalogue density established; internal rolling system omitted')
    # These are companion-rail specifications, not measurements of the block.
    # A block-only insertion cannot establish the rail interface or kg/m.
    rail = RAILS[part.size]
    rail_source = f"{rail['source']}, G99TE24-2410 (2024), printed p.{rail['page']}"
    for label in ('WR', 'HR', 'HC', 'D', 'h', 'd', 'P', 'E'):
        declared_gap(rows, 'companion rail ' + label, float(rail[label]), rail_source,
                     'Companion rail is not modelled; no independent rail measurement')
    declared_gap(rows, 'companion rail mass kg/m', float(rail['rail_kg_m']), rail_source,
                 'Companion rail is not modelled; no stated, cited density')
    return rows

def depth_commands(part):
    """Pick each blind bore floor and the adjacent upper mounting plane.

    Catalogue values locate the probes; only the returned face distance is a
    measurement. A missing floor or a failed pick cannot become a GAP/pass.
    """
    spec = BLOCKS[part.model]
    if not spec.get('tap_depth'):
        return []
    length, pitch, width_pitch, top, depth, diameter = (
        float(spec[k]) for k in ('L', 'C', 'B', 'H', 'tap_depth', 'nominal_M'))
    commands = []
    for x in ((length-pitch)/2, (length+pitch)/2):
        for y in (-width_pitch/2, 0, width_pitch/2):
            # Move towards the centre, outside the circular opening while
            # staying on the top plane even for the narrowest edge offset.
            adjacent_y = y + (diameter if y < 0 else -diameter)
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                {'type': 'face', 'body': 'Block', 'point': [x, y, top-depth]},
                {'type': 'face', 'body': 'Block', 'point': [x, adjacent_y, top]}]}})
    return commands


def check(part, design, out):
    commands = [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': 'Block'}}]
    commands.extend(depth_commands(part))
    result = run_measure(design, commands, out, 'crg-block')
    faces = result[1]['faces'] if isinstance(result[1], dict) else result[1][0]['faces']
    return evaluate(part, result[0], faces,
                    [row.get('distance_mm') for row in result[2:]])
