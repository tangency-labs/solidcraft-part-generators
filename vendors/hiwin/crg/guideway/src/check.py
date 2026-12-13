"""Independent model measurements; omitted labels remain GAPs."""
from runtime.check import GAP, Rows, run_measure, hole_cylinders
from .guideway import BLOCKS, RAILS, END_JIGS, INSTALLATION, PROTECTION_LENGTHS, PROTECTION_THICKNESS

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
    # The hole centers use X=0 at the left end and Y=0 at the rail
    # centerline. Length alone cannot establish either end's relationship
    # to that interface: a displaced envelope can retain the right length.
    for label, axis, expected_low, expected_high in (
            ('L', 0, 0., float(spec['L'])),
            ('W', 1, -float(spec['W'])/2, float(spec['W'])/2)):
        rows.num(label + ' minimum datum', expected_low,
                 low[axis] if low else None, .005, source)
        rows.num(label + ' maximum datum', expected_high,
                 high[axis] if high else None, .005, source)
    square = bool(spec.get('tap_depth'))
    # All blocks carry six nominal mounting bores (pp.183–185).
    holes = hole_cylinders(faces or [])
    rows.eq('six nominal mounting holes', 6, len(holes), source)
    # Pair by spatial order; the expected centers come from the catalog,
    # never from the recipe's configuration table.
    holes.sort(key=lambda h: (h['origin'][0] >= float(spec['L'])/2, h['origin'][1]))
    expected_centers = [(x, y)
                        for side in (-1, 1)
                        for y in (-float(spec['B'])/2, 0, float(spec['B'])/2)
                        for x in [(float(spec['L']) + side * float(spec['C1'] if y == 0 and not square else spec['C']))/2]]
    for index, (x, y) in enumerate(expected_centers):
        hole = holes[index] if index < len(holes) else None
        rows.num(f'nominal_M hole {index+1}', float(spec['nominal_M']),
                 2*hole['radius'] if hole else None, .005, source)
        # A nominal mounting bore is normal to the mounting plane. Measure
        # lateral drift over its specified depth rather than accepting a
        # direction merely because its Z component is close to one.
        bore_depth = (float(spec['tap_depth']) if square else
                      float(spec['H']) - float(spec['H1']))
        direction = hole['axis'] if hole else None
        for axis in (0, 1):
            drift = (bore_depth * direction[axis] / abs(direction[2])
                     if direction and abs(direction[2]) > 1e-12 else None)
            rows.num(f'hole {index+1} axis drift {axis}', 0., drift, .005, source)
        for axis, expected in enumerate((x, y)):
            rows.num(f'hole {index+1} center {axis}', expected,
                     hole['origin'][axis] if hole else None, .005, source)
    for label, axis, a, b in [('B', 1, 0, 2), ('C', 0, 0, 3)]:
        actual = abs(holes[b]['origin'][axis]-holes[a]['origin'][axis]) if len(holes) == 6 else None
        rows.num(label, float(spec[label]), actual, .005, source)
    if not square:
        actual = abs(holes[4]['origin'][0]-holes[1]['origin'][0]) if len(holes) == 6 else None
        rows.num('C1', float(spec['C1']), actual, .005, source)
    for index in range(6):
        # Flange depth is an envelope consistency check, not the printed T
        # dimension: the flange profile has not yet been modeled.
        expected_depth = (float(spec['tap_depth']) if square else
                          float(spec['H']) - float(spec['H1']))
        label = 'tap_depth' if square else 'envelope mounting plane separation'
        rows.num(f'{label} hole {index+1}', expected_depth,
                 depths[index] if index < len(depths) else None, .005, source)
    for index, hole in enumerate(holes):
        # The edge offset B1 is a labeled dimension, independently read
        # from the outer side plane and the adjacent bore axis.
        y = hole['origin'][1]
        if index % 3 == 1:
            continue  # Center-row holes do not carry the B1 edge dimension.
        actual = min(abs(y-low[1]), abs(high[1]-y)) if low and high else None
        rows.num(f'B1 hole {index+1}', float(spec['B1']), actual, .005, source)
    for key in ('H' ,'H1','N','W','B','B1','K2','G','nominal_M','tap_depth','T','H2','H3','C','L1','L','K1','C1','T1'):
        if not spec.get(key):
            continue
        if key in ('B', 'C', 'nominal_M', 'B1', 'tap_depth') or (not square and key == 'C1'):
            continue
        if key in ('L', 'W', 'H', 'H1'):
            rows.num(key, float(spec[key]), measured.get(key), .005, source)
        else:
            declared_gap(rows, key, float(spec[key]), source, 'Not independently measured; incomplete envelope design')
    # Table 2-10-17 distinguishes the nominal length from the maximum
    # including screw heads and seal lips. An envelope without those parts
    # cannot establish that maximum, even when its nominal L agrees.
    protection_source = 'S179, G99TE24-2410 (2024), printed p.179'
    load = part.model[-2]
    protection = PROTECTION_LENGTHS['CRG' + part.size + load, 'SS']
    rows.num('standard protection nominal L', float(protection['L']),
             measured.get('L'), .005, protection_source)
    declared_gap(rows, 'standard protection maximum L',
                 float(protection['maximum_L']), protection_source,
                 'Screw heads and seal lips are not modeled')
    # The optional lengths are printed specifications too. A standard
    # insertion cannot measure another protection configuration; report
    # each missing measurement rather than silently dropping those labels.
    for option in ('ZZ', 'DD', 'KK'):
        optional = PROTECTION_LENGTHS['CRG' + part.size + load, option]
        optional_source = (f"{optional['source']}, G99TE24-2410 (2024), "
                           f"printed p.{optional['page']}, table 2-10-17")
        for label in ('L', 'maximum_L'):
            declared_gap(rows, option + ' protection ' + label,
                         float(optional[label]), optional_source,
                         'Optional protection configuration is not modeled; '
                         'standard block length is not its measurement')
    for label in ('t1', 't2'):
        declared_gap(rows, 'dust protection ' + label,
                     float(PROTECTION_THICKNESS[part.size][label]),
                     protection_source,
                     'End seals and scrapers are not modeled')
    installation = INSTALLATION[part.size]
    installation_source = ("S182, G99TE24-2410 (2024), printed p.182, "
                           "table 2-10-21")
    # H1 is measured from the bottom plane to the rail mounting datum Z=0.
    # The other four values constrain mating equipment, not block geometry.
    rows.num('installation clearance H1', float(installation['H1']),
             low[2] if low else None, .005, installation_source)
    for label in ('r1_max', 'r2_max', 'E1', 'E2'):
        declared_gap(rows, 'installation ' + label,
                     float(installation[label]), installation_source,
                     'Mating mounting surface is not modeled; installation '
                     'limit is not a block fillet or shoulder measurement')
    declared_gap(rows, 'block mass kg', float(spec['block_kg']), source, 'No catalog density established; internal rolling system omitted')
    # These are companion-rail specifications, not measurements of the block.
    # A block-only insertion cannot establish the rail interface or kg/m.
    rail = RAILS[part.size]
    rail_source = f"{rail['source']}, G99TE24-2410 (2024), printed p.{rail['page']}"
    for label in ('WR', 'HR', 'HC', 'D', 'h', 'd', 'P', 'E'):
        declared_gap(rows, 'companion rail ' + label, float(rail[label]), rail_source,
                     'Companion rail is not modeled; no independent rail measurement')
    declared_gap(rows, 'companion rail mass kg/m', float(rail['rail_kg_m']), rail_source,
                 'Companion rail is not modeled; no stated, cited density')
    # End jigs have their own printed dimensions, including labels that
    # overlap block labels. Keep their identity and source separate.
    for material in ('plastic', 'metal'):
        jig = END_JIGS[part.size, material]
        jig_source = f"{jig['source']}, G99TE24-2410 (2024), printed p.{jig['page']}"
        for label in ('H3', 'HC', 'H2', 'N', 'N1', 'N2', 'B', 'B1'):
            declared_gap(rows, material + ' end jig ' + label,
                         float(jig[label]), jig_source,
                         'End jig is not modeled; no independent measurement')
    return rows

def depth_commands(part):
    """Pick the lower and upper mounting planes beside each bore.

    Catalog values locate the probes; only the returned face distance is a
    measurement. Blind bores use their floor; through bores use adjacent
    bottom material because no face exists in the opening.
    """
    spec = BLOCKS[part.model]
    square = bool(spec.get('tap_depth'))
    length, pitch, width_pitch, top, depth, diameter = (
        float(spec[k]) for k in ('L', 'C', 'B', 'H', 'H1', 'nominal_M'))
    depth = float(spec['tap_depth']) if square else top-depth
    commands = []
    for side in (-1, 1):
        for y in (-width_pitch/2, 0, width_pitch/2):
            bore_pitch = float(spec['C1']) if y == 0 and not square else pitch
            x = (length + side*bore_pitch)/2
            # Move towards the center, outside the circular opening while
            # staying on the top plane even for the narrowest edge offset.
            adjacent_y = y + (diameter if y < 0 else -diameter)
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                {'type': 'face', 'body': 'Block', 'point': [x, y if square else adjacent_y, top-depth]},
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
