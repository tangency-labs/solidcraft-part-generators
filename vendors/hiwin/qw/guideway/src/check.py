"""Independent partial QW measurements, in XYZ (length Y, rail base Z=0).

Unmeasured block dimensions and masses remain explicit GAP rows.
No model is built here; these hooks do not establish complete catalog fit.
"""
from dataclasses import replace

from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .catalogue import BLOCK_PATTERNS, DIMENSIONS, read


def require_supported(part):
    """Recognition of a catalog request does not establish its geometry."""
    if part.special_block or part.special_rail:
        raise ValueError('p.120 E is a special request: manufacturer dimensions required')
    if part.kind in ('rail', 'assembly') and part.mounting != 'R':
        raise ValueError('p.120 T bottom-mounted rail: independent bore checks not implemented')
    if 'RC' in part.options:
        raise ValueError('p.120 RC reinforced cap: independent geometry checks not implemented')
    if part.axis_rails:
        raise ValueError('p.120 matched multi-rail axis set: independent checks not implemented')


def evaluate_rail(part, measurement, faces, depths=None):
    require_supported(part)
    if part.kind != 'rail':
        raise ValueError('QW block and assembly measurement is not implemented')
    spec_rows = [r for r in DIMENSIONS if r['model'] == 'QWH'+part.size+'CA']
    spec = {r['label']: r['value'] for r in spec_rows}
    source = 'S129 p.129; S128 p.128 Table 2-7-18'
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed rail', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    bbox = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    lo, hi = bbox.get('min'), bbox.get('max')
    for label, axis, expected in [('WR', 0, float(spec['WR'])),
                                  ('rail length', 1, part.length),
                                  ('HR', 2, float(spec['HR']))]:
        rows.num(label, expected, hi[axis]-lo[axis] if lo and hi else None, .005, source)
    rows.num('rail center X', 0, (hi[0]+lo[0])/2 if lo and hi else None, .005,
             source, 'Assembly datum: rail centered on X=0')
    rows.num('rail base Z', 0, lo[2] if lo else None, .005,
             source, 'Assembly datum: rail base Z=0')
    cylinders = [c for c in hole_cylinders(faces) if abs(c['axis'][2]) > .999]
    # The end view labels WB between TWO longitudinal mounting rows.
    # Page 128 explicitly calls the total number of bores 2 x n.
    expected_positions = [(x, y) for x in (-float(spec['WB'])/2, float(spec['WB'])/2)
                          for y in part.rail_holes()]
    by_position = {}
    for cylinder in cylinders:
        key = tuple(round(v, 5) for v in cylinder['origin'][:2])
        by_position.setdefault(key, []).append(cylinder)
    actual = sorted(by_position.items())
    rows.eq('mounting position count (2 x n)', len(expected_positions), len(actual), source)
    measured_centres = []
    for i, (expected_x, expected_y) in enumerate(expected_positions):
        group = sorted(actual[i][1], key=lambda c: c['radius']) if i < len(actual) else []
        rows.eq(f'coaxial bore surfaces {i+1}', 2, len(group), source)
        for index, label in enumerate(('d', 'D')):
            cylinder = group[index] if len(group) == 2 else None
            rows.num(f'{label} diameter {i+1}', float(spec[label]),
                     2*cylinder['radius'] if cylinder else None, .005, source)
            origin = cylinder['origin'] if cylinder else None
            rows.num(f'{label} hole {i+1} centre X', expected_x,
                     origin[0] if origin else None, .005, source)
            y = origin[1]-lo[1] if origin and lo else None
            rows.num(f'{label} hole {i+1} from end', expected_y, y, .005, source)
        measured_centres.append(group[0]['origin'] if len(group) == 2 else None)
    n = len(part.rail_holes())
    # Direct differences of measured centres also expose pitch and row spacing.
    for i in range(n):
        left, right = measured_centres[i], measured_centres[n+i]
        rows.num(f'WB {i+1}', float(spec['WB']),
                 right[0]-left[0] if left and right else None, .005, source)
    for side in range(2):
        for i in range(n-1):
            first, second = measured_centres[side*n+i:side*n+i+2]
            rows.num(f'P row {side+1} interval {i+1}', float(spec['P']),
                     second[1]-first[1] if first and second else None, .005, source)
        first, last = measured_centres[side*n], measured_centres[(side+1)*n-1]
        end = part.rail_holes()[0]
        rows.num(f'E row {side+1} start', end,
                 first[1]-lo[1] if first and lo else None, .005, source)
        rows.num(f'E row {side+1} finish', end,
                 hi[1]-last[1] if last and hi else None, .005, source)
    # h is measured between the top face and the annular counterbore
    # floor, not from the arbitrary axial origin of a cylindrical surface.
    for i in range(len(expected_positions)):
        if depths is None:
            rows.rows.append((GAP, f'h counterbore {i+1}', spec['h'], '-', '', source,
                              'DECLARED GAP: counterbore floor measurement unavailable'))
        else:
            value = depths[i] if i < len(depths) else None
            rows.num(f'h counterbore {i+1}', float(spec['h']), value, .005, source)
    # No material density is stated by these source pages. A volume-derived
    # mass would invent a material constant; retain the printed mass as a GAP,
    # with no fabricated measured value and no pass credit.
    rows.rows.append((GAP, 'rail mass kg/m', spec['rail_kg_m'], '-', '', source,
                      'DECLARED GAP: no cited material density; mass not calculated'))
    return rows


def evaluate_block(part, measurement, faces=None):
    """Check block bounds in the assembly datum; expose every remaining label.

    W and L are extents. H and H1 are elevations from the rail base, not
    block thicknesses. The reader must not translate a standalone block to
    Z=0: that would erase the independently measurable assembly clearance.
    """
    require_supported(part)
    if part.kind != 'block':
        raise ValueError('QW block evaluation requires a block code')
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed block', 1,
            len(bodies) if all(b.get('closed') for b in bodies) else 0,
            'S129 p.129; S130 p.130')
    bbox = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    lo, hi = bbox.get('min'), bbox.get('max')
    measured = {
        'W': hi[0]-lo[0] if lo and hi else None,
        'L': hi[1]-lo[1] if lo and hi else None,
        'H': hi[2] if hi else None,
        'H1': lo[2] if lo else None,
    }
    protection_option = next((o for o in part.options if o in ('ZZ', 'DD', 'KK')), 'SS')
    if protection_option != 'SS':
        # L in pp.129–130 is the standard block, not the protected envelope.
        # Measuring the full envelope cannot independently recover that L.
        measured.pop('L')
        rows.num('protected block length '+protection_option,
                 float(part.protection['length']),
                 hi[1]-lo[1] if lo and hi else None, .005, 'S126 p.126')
    # Printed four/six nominal mounting bores, measured from cylinder axes.
    # Sorting longitudinally, then transversely, preserves the row
    # correspondence if a bore has moved. Neither the centre nor the edge offsets use a design table.
    spec = part.spec
    source = ('S129 p.129' if part.model.startswith('QWH') else 'S130 p.130')
    if faces is not None:
        holes = sorted((h for h in hole_cylinders(faces)
                        if abs(h['axis'][2]) > .999),
                       key=lambda h: (h['origin'][1], h['origin'][0]))
        expected_count = int(BLOCK_PATTERNS[part.model]['hole_count'])
        per_row = expected_count // 2
        rows.eq('nominal mounting hole count', expected_count, len(holes), source)
        valid = len(holes) == expected_count
        centres = [h['origin'] for h in holes] if valid else []
        diameter = float(spec['M'].split('x')[0][1:])
        for i in range(expected_count):
            rows.num(f'M nominal diameter {i+1}', diameter,
                     2*holes[i]['radius'] if valid else None, .005, source)
        # The plan views show two longitudinal rows, including six-hole
        # blocks: their extra holes form a middle TRANSVERSE column.
        for line in range(2):
            left = centres[line*per_row] if valid else None
            right = centres[(line+1)*per_row-1] if valid else None
            rows.num(f'B row {line+1}', float(spec['B']),
                     right[0]-left[0] if valid else None, .005, source)
            for side, value in [('left', left[0]-lo[0] if left and lo else None),
                                ('right', hi[0]-right[0] if right and hi else None)]:
                rows.num(f'B1 {side} row {line+1}', float(spec['B1']), value, .005, source)
            for column in range(1, per_row):
                point = centres[line*per_row+column] if valid else None
                rows.num(f'mounting row alignment {line+1}.{column+1}', 0,
                         point[1]-left[1] if valid else None, .005, source)
        for column in range(per_row):
            first = centres[column] if valid else None
            last = centres[per_row+column] if valid else None
            rows.num(f'C column {column+1}', float(spec['C']),
                     last[1]-first[1] if valid else None, .005, source)
            rows.num(f'mounting column alignment {column+1}', 0,
                     last[0]-first[0] if valid else None, .005, source)
        rows.rows.append((GAP, 'mounting pattern longitudinal location',
                          'drawn-only', '-', '', source,
                          'DECLARED GAP: C fixes spacing, not position relative to block ends; '
                          'vector measurement required'))
        if per_row == 3:
            rows.rows.append((GAP, 'middle mounting column transverse position',
                              'drawn-only', '-', '', source,
                              'DECLARED GAP: no printed ordinate; vector measurement required'))
    # Rail labels belong to the separate rail checker, not the block body.
    rail_labels = {'WR', 'WB', 'HR', 'D', 'h', 'd', 'P', 'E', 'rail_kg_m'}
    for spec in DIMENSIONS:
        if spec['model'] != part.model or spec['label'] in rail_labels:
            continue
        label = spec['label']
        source = spec['source']+' p.'+spec['page']
        if spec['value'] == '-':
            # The catalog's dash is not a zero dimension or a pass.
            continue
        if label in measured:
            rows.num(label, float(spec['value']), measured[label], .005, source)
        elif faces is not None and label in {'B', 'B1', 'C'}:
            continue  # measured individually for both rows/columns above
        else:
            reason = ('no cited material density or block material composition'
                      if label == 'block_kg' else
                      ('base block length obscured by selected protection'
                       if label == 'L' and protection_option != 'SS' else
                       'independent feature measurement not implemented'))
            rows.rows.append((GAP, label, spec['value'], '-', '', source,
                              'DECLARED GAP: '+reason))
    rows.rows.extend(auxiliary_rows(part).rows)
    return rows


def evaluate_assembly(part, rail, blocks):
    """Evaluate separately measured components without inferring body identity.

    Each component supplies measurement, faces and (for the rail) depths.
    The caller must identify the rail and blocks from the inserted design;
    these measurements are never reconstructed from the assembly envelope.
    """
    require_supported(part)
    if part.kind != 'assembly':
        raise ValueError('QW assembly evaluation requires an assembly code')
    rows = Rows()
    source = 'S129 p.129' if part.model.startswith('QWH') else 'S130 p.130'
    rows.eq('assembly block count', part.count, len(blocks), 'S120 p.120')
    rail_part = replace(part, kind='rail', model='', count=0, options=())
    rail_rows = evaluate_rail(rail_part, rail.get('measurement', {}),
                              rail.get('faces', []), rail.get('depths'))
    rows.rows.extend((r[0], 'rail: '+r[1], *r[2:]) for r in rail_rows.rows)
    rail_bodies = rail.get('measurement', {}).get('bodies', [])
    rail_box = rail_bodies[0].get('bbox', {}) if len(rail_bodies) == 1 else {}
    rail_lo, rail_hi = rail_box.get('min'), rail_box.get('max')
    block_part = replace(part, kind='block', length=0, count=0)
    for index, component in enumerate(blocks):
        measurement = component.get('measurement', {})
        checked = evaluate_block(block_part, measurement, component.get('faces', []))
        prefix = f'block {index+1}: '
        rows.rows.extend((r[0], prefix+r[1], *r[2:]) for r in checked.rows
                         if r[1] != 'N')
        bodies = measurement.get('bodies', [])
        box = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
        lo, hi = box.get('min'), box.get('max')
        valid = lo and hi and rail_lo and rail_hi
        # N is the printed side overhang relative to the actual rail sides.
        # Widths alone would miss a laterally displaced block.
        for side, measured in (
                ('left', rail_lo[0]-lo[0] if valid else None),
                ('right', hi[0]-rail_hi[0] if valid else None)):
            rows.num(prefix+'N '+side, float(part.spec['N']), measured, .005, source)
    return rows


def auxiliary_rows(part):
    """Expose printed accessory dimensions without granting unmeasured passes.

    Installation shoulders and corner limits on p.127 belong to the mating
    support, not the inserted part. They are deliberately not part dimensions.
    O-ring tolerance is a band on its width, not a second geometric feature.
    """
    rows = Rows()
    if part.kind == 'rail':
        return rows
    tables = [
        ('lubrication.csv', ('oring_do', 'oring_width', 'Tmax')),
        ('seals.csv', ('t1', 't2')),
    ]
    for filename, labels in tables:
        for spec in read(filename):
            if spec['size'] != part.size:
                continue
            source = spec['source']+' p.'+spec['page']
            for label in labels:
                note = 'DECLARED GAP: accessory feature measurement not implemented'
                if label == 'oring_width':
                    note += '; printed tolerance +/-'+spec['oring_tolerance']+' mm'
                rows.rows.append((GAP, label, spec[label], '-', '', source, note))
    protection = part.protection
    rows.rows.append((GAP, 'maximum protection projection length',
                      protection['max_length'], '-', '', 'S126 p.126',
                      'DECLARED GAP: screw/lip projection measurement not implemented'))
    return rows


def check(part, design, out):
    require_supported(part)
    if part.kind == 'assembly':
        raise ValueError('QW assembly measurement is not implemented')
    if part.kind == 'block':
        result = run_measure(design, [
            {'command': 'inspect.measure', 'params': {}},
            {'command': 'model.faces', 'params': {'body': 'Rail' if part.kind == 'rail' else 'Block'}},
        ], out, 'qw-block')
        face_result = result[1]
        faces = face_result['faces'] if isinstance(face_result, dict) else face_result[0]['faces']
        return evaluate_block(part, result[0], faces)
    spec = {r['label']: r['value'] for r in DIMENSIONS
            if r['model'] == 'QWH'+part.size+'CA'}
    commands = [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': 'Rail' if part.kind == 'rail' else 'Block'}},
    ]
    # The probe radius is strictly inside the annular floor (d/2, D/2).
    # The top-face point lies beyond the counterbore, still within the rail.
    floor_offset = (float(spec['d'])+float(spec['D']))/4
    top_offset = (float(spec['D'])+float(spec['WB']))/4
    for x in (-float(spec['WB'])/2, float(spec['WB'])/2):
        for y in part.rail_holes():
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                {'type': 'face', 'body': 'Rail',
                 'point': [x-top_offset if x > 0 else x+top_offset, y, float(spec['HR'])]},
                {'type': 'face', 'body': 'Rail',
                 'point': [x-floor_offset if x > 0 else x+floor_offset, y, float(spec['HR'])-float(spec['h'])]},
            ]}})
    result = run_measure(design, commands, out, 'qw-rail')
    face_result = result[1]
    faces = face_result['faces'] if isinstance(face_result, dict) else face_result[0]['faces']
    return evaluate_rail(part, result[0], faces,
                         [value.get('distance_mm') for value in result[2:]])
