"""Independent catalog checks with explicit declarations for missing features."""
import csv
import math
import json
import os
from pathlib import Path
from dataclasses import replace
from runtime.check import Rows, run_measure, hole_cylinders
from .guideway import DATA, BLOCKS

with (DATA/'side_step.csv').open(newline='') as f:
    STEP_DEPTH = {r['key']: float(r['depth']) for r in csv.DictReader(f)}
with (DATA/'dimensions.csv').open(newline='') as f:
    SPEC = list(csv.DictReader(f))

with (DATA/'protection_specs.csv').open(newline='') as f:
    PROTECTION_SPEC = list(csv.DictReader(f))

RAIL_DIMENSIONS = frozenset(('WR', 'HR', 'D', 'h', 'd', 'P', 'E', 'rail_kg_m'))
MASS_DIMENSIONS = frozenset(('block_kg', 'rail_kg_m'))


# Explicit feature inventory, not a fallback for failed inspection. Remove an
# entry only when both the recipe feature and its independent probe exist.
UNMODELED_BLOCK_DIMENSIONS = {}


def spec_rows(part):
    """Select catalog rows for the requested component, without design tables."""
    if part.kind != 'block':
        # Ordered cut length is an independent envelope requirement. The
        # shared EG rail uses p.56 Eq.2.2 for equal cut ends.
        yield dict(model='rail', dimension='rail_length', value=str(part.length),
                   source='S109', page='109')
    model = part.block or 'QEH'+part.size+'CA'
    for row in SPEC:
        if row['model'] != model:
            continue
        rail = row['dimension'] in RAIL_DIMENSIONS
        if part.kind == 'rail' and not rail:
            continue
        if part.kind == 'block' and rail:
            continue
        if row['dimension'] == 'L':
            # Standard and optional protection lengths have the same definition;
            # the parenthesized maximum includes screws and seal lips separately.
            protection_model = 'QE' + part.size + part.block[-2]
            for protection in PROTECTION_SPEC:
                if (protection['model'] == protection_model
                        and protection['protection'] == part.protection):
                    yield dict(row, dimension=protection['dimension'],
                               value=protection['value'],
                               source=protection['source'], page=protection['page'])
        elif rail and row['dimension'] == 'E':
            pitch = next(float(r['value']) for r in SPEC
                         if r['model'] == model and r['dimension'] == 'P')
            count = math.ceil(part.length / pitch)
            yield dict(row, value=str((part.length-(count-1)*pitch)/2),
                       source='S056', page='56')
        else:
            yield row


def evaluate(part, measurements):
    rows = Rows()
    specs = list(spec_rows(part))
    # GAP decisions use the same independent ledger as numeric checks.
    # Reader tables drive the recipe and cannot establish its expectations.
    for row in specs:
        name = row['dimension']
        source = row['source']+' p.'+row['page']
        if name in MASS_DIMENSIONS:
            # No density or calculated mass exists: report a declaration, never
            # a numeric pass or a failed measurement disguised as a GAP.
            rows.rows.append(('GAP', name, row['value'], '-', '', source,
                              'DECLARED GAP: no cited material density.'))
        elif part.kind != 'rail' and name in UNMODELED_BLOCK_DIMENSIONS:
            rows.rows.append(('GAP', name, row['value'], '-', '', source,
                              'DECLARED GAP: '+UNMODELED_BLOCK_DIMENSIONS[name]))
        elif (part.kind != 'block' and name == 'P'
              and measurements.get('mounting_station_count') == 1
              and math.ceil(part.length/float(row['value'])) == 1):
            rows.rows.append(('GAP', name, row['value'], '-', '', source,
                              'DECLARED GAP: a single mounting station has no measurable pitch.'))
        elif measurements.get(name) is not None:
            rows.num(name,float(row['value']),measurements[name],.005,source,
                     'Outer block sides against centered printed WR (no rail body).'
                     if name == 'N' and part.kind == 'block' else
                     'Left side seen from the grease nipple end (-X).' if name == 'T' else '')
        else:
            rows.num(name,float(row['value']),None,.005,source,
                     measurements.get('rail_inspection_error',
                                      'Independent model measurement unavailable.')
                     if name in RAIL_DIMENSIONS else
                     'Independent model measurement unavailable.')
    if any(row['dimension'] == 'T' for row in specs):
        rows.num('side step depth, left side seen from the grease nipple end (-X)', STEP_DEPTH[part.block[:3]],
                 measurements.get('step_depth'), .005, 'G99TE24-2410 pp.116-118, drawn-only')
        rows.eq('steps on the right side seen from the nipple end (+X)', 0,
                measurements.get('right_steps'), 'G99TE24-2410 pp.116-118')
    return rows

def closed_bounds(measurement):
    """Accept only one closed body with finite, positive XYZ extents.

    Invalid inspection replies must leave dimensions unmeasured, including
    when booleans or NaNs could otherwise enter arithmetic as numeric values.
    """
    bodies = measurement.get('bodies', [])
    if len(bodies) != 1 or not bodies[0].get('closed'):
        return None
    bounds = bodies[0].get('bbox', {})
    lo, hi = bounds.get('min'), bounds.get('max')
    if not isinstance(lo, (list, tuple)) or not isinstance(hi, (list, tuple)):
        return None
    if len(lo) != 3 or len(hi) != 3:
        return None
    if any(isinstance(v, bool) or not isinstance(v, (int, float))
           or not math.isfinite(v) for v in (*lo, *hi)):
        return None
    if any(a >= b for a, b in zip(lo, hi)):
        return None
    return lo, hi


def inspected_faces(reply):
    """Accept the host's object or single-body list response without guessing.

    An absent or ambiguous face payload cannot establish a mounting feature.
    Return None so the independent probes leave those dimensions unavailable.
    """
    if isinstance(reply, list):
        if len(reply) != 1:
            return None
        reply = reply[0]
    if not isinstance(reply, dict):
        return None
    faces = reply.get('faces')
    return faces if isinstance(faces, list) else None


def measured_cylinders(faces):
    """Validate inspection data before consolidating split cylindrical walls.

    An invalid surface must invalidate the pattern, rather than disappear
    and leave a matching subset. Infinite axes and nonpositive radii cannot
    establish nominal hole dimensions. An empty list is a valid inspection
    result with no measurable bores; None signals malformed inspection data.
    """
    if not isinstance(faces, list):
        return None
    normalized = []
    for face in faces:
        if not isinstance(face, dict):
            return None
        cylinder = face.get('cylinder')
        if cylinder is None:
            continue
        if not isinstance(cylinder, dict):
            return None
        radius = cylinder.get('radius')
        if (isinstance(radius, bool) or not isinstance(radius, (int, float))
                or not math.isfinite(radius) or radius <= 0):
            return None
        for key in ('axis', 'origin'):
            vector = cylinder.get(key)
            if not isinstance(vector, (list, tuple)) or len(vector) != 3:
                return None
            if any(isinstance(v, bool) or not isinstance(v, (int, float))
                   or not math.isfinite(v) for v in vector):
                return None
        norm = math.hypot(*cylinder['axis'])
        if not math.isfinite(norm) or norm == 0:
            return None
        axis = [v/norm for v in cylinder['axis']]
        normalized.append({'cylinder': dict(cylinder, axis=axis)})
    return hole_cylinders(normalized)


def rail_measurements(part, measurement, faces, diagnostic=None):
    """Probe a rail in XYZ = width, length, height; never use design tables.

    Keep the worst residual for repeated dimensions: averaging would hide a
    misplaced hole. Cylinder origins are projected by hole_cylinders so split
    walls and reversed surface axes do not create extra holes.
    """
    def rejected(reason, result):
        if diagnostic is not None:
            diagnostic['rejection'] = reason
        return result

    if diagnostic is not None:
        diagnostic['rejection'] = None
    bounds = closed_bounds(measurement)
    if bounds is None:
        return rejected('Rail bounds are not one finite closed body.', {})
    lo, hi = bounds
    result = dict(WR=hi[0]-lo[0], rail_length=hi[1]-lo[1], HR=hi[2]-lo[2])
    cylinders = measured_cylinders(faces)
    # A rail has only vertical mounting bores. Unexpected cylinders must not
    # disappear through a filter and leave an apparently correct subset.
    if cylinders is None:
        return rejected('Malformed or unavailable face inspection.', result)
    if not cylinders:
        return rejected('No cylindrical mounting walls were inspected.', result)
    if any(abs(c['axis'][2]) < .999999 for c in cylinders):
        return rejected('A cylindrical wall is not vertical.', result)
    stations = []
    for cylinder in sorted(cylinders, key=lambda c: c['origin'][1]):
        x, y, _ = cylinder['origin']
        radius = cylinder['radius']
        # A complete nominal mounting bore must lie inside the rail envelope.
        # Reject stations outside the solid or counterbores breaking through a cut end.
        if (abs(x-(lo[0]+hi[0])/2) > .005
                or x-radius < lo[0]-.005 or x+radius > hi[0]+.005
                or y-radius < lo[1]-.005 or y+radius > hi[1]+.005):
            return rejected('A mounting wall is off-center or outside the rail bounds.', result)
        if not stations or abs(y-stations[-1][0]) > .005:
            stations.append((y, []))
        stations[-1][1].append(2*cylinder['radius'])
    if any(len(diameters) != 2 for _, diameters in stations):
        return rejected('A mounting station does not have two distinct bore diameters.', result)
    expected = {r['dimension']: float(r['value']) for r in spec_rows(part)
                if r['dimension'] in ('d', 'D', 'P', 'E')}

    def worst(label, values):
        return max(values, key=lambda v: abs(v-expected[label]))

    result['mounting_station_count'] = len(stations)
    result['d'] = worst('d', [min(ds) for _, ds in stations])
    result['D'] = worst('D', [max(ds) for _, ds in stations])
    result['E'] = worst('E', [stations[0][0]-lo[1], hi[1]-stations[-1][0]])
    if len(stations) > 1:
        result['P'] = worst('P', [b[0]-a[0] for a, b in zip(stations, stations[1:])])
    # Cylinder origins do not encode finite wall depth. h is supplied only by
    # the separate face-distance probes in check().
    return result


def depth_commands(part, measurement, faces):
    """Probe each observed counterbore shoulder against the rail top face.

    Use the independent catalog only to select points inside the annular
    shoulder. The returned distance, never the point separation, supplies h.
    Missing faces must remain failed measurements in SolidCraft.
    """
    actual = rail_measurements(part, measurement, faces)
    if not all(k in actual for k in ('d', 'D', 'E')):
        return []
    spec = {r['dimension']: float(r['value']) for r in spec_rows(part)
            if r['dimension'] in ('d', 'D', 'h')}
    bounds = measurement['bodies'][0]['bbox']
    top = bounds['max'][2]
    center = (bounds['min'][0] + bounds['max'][0])/2
    shoulder_x = center + (spec['d'] + spec['D'])/4
    top_x = center + (actual['D'] + actual['WR'])/4
    stations = []
    for y in sorted(c['origin'][1] for c in measured_cylinders(faces)):
        if not stations or abs(y-stations[-1]) > .005:
            stations.append(y)
    return [{'command': 'inspect.measure', 'params': {'items': [
        {'type': 'face', 'body': part.code, 'point': [top_x, y, top]},
        {'type': 'face', 'body': part.code,
         'point': [shoulder_x, y, top-spec['h']]}]}}
        for y in stations]


def measured_depth(replies, count, expected):
    """All shoulders must respond; retain the worst error across the rail."""
    if not count or len(replies) != count:
        return None
    values = [reply.get('distance_mm') for reply in replies]
    if any(isinstance(v, bool) or not isinstance(v, (int, float))
           or not math.isfinite(v) or v < 0 for v in values):
        return None
    return max(values, key=lambda v: abs(v-expected))


def block_measurements(measurement):
    """Measure the block envelope in the rail datum frame (XYZ = W,L,H).

    The protected overall envelope is L_max, not the shorter printed L.
    H and H1 refer to the rail base datum Z=0, not the block's own height.
    Refuse incomplete or nonfinite bounds rather than producing false passes.
    """
    bounds = closed_bounds(measurement)
    if bounds is None:
        return {}
    lo, hi = bounds
    return dict(W=hi[0]-lo[0], L_max=hi[1]-lo[1], H=hi[2], H1=lo[2])


def split_measurements(measurement, selector, expected_length=None):
    """Measure named steel, seal ends and nipple; missing pieces cannot pass L."""
    bodies = measurement.get('bodies', [])
    def bounds(name):
        matches = [b for b in bodies if b.get('name') == name]
        return closed_bounds({'bodies': matches})
    steel = bounds(selector)
    if steel is None:
        return {}
    lo, hi = steel
    result = block_measurements({'bodies': [b for b in bodies if b.get('name') == selector]})
    result.pop('L_max', None)
    result['L1'] = hi[1]-lo[1]
    a, b = bounds(selector+' sealA'), bounds(selector+' sealB')
    if a and b:
        center = (lo[1]+hi[1])/2
        # Both ends independently: a shifted or asymmetric seal must fail.
        values = [2*(center-a[0][1]), 2*(b[1][1]-center)]
        result['L'] = max(values, key=lambda v: abs(v-expected_length)) if expected_length is not None else max(values)
        nipple = bounds(selector+' nipple')
        if nipple:
            result['G'] = a[0][1]-nipple[0][1]
    caps = [bounds(selector+' cap'+tag) for tag in ('A', 'B')]
    if a and b and all(caps):
        result['L_max'] = max(b[1][1], caps[1][1][1])-min(a[0][1], caps[0][0][1])
    return result


def block_step_measurements(part, measurement, faces):
    """Find the downward side lands of the steel body.

    Left and right are as seen from the grease nipple end. The nipple is at -Y,
    so the viewer's left is -X: only that side steps in at T (pp.116-118), and
    'right_steps' counts lands on the other one. A flange underside (T1) is on
    both sides. Hole floors face upward and cannot establish T. Missing lands on
    either end leave the dimension unavailable, never a GAP.
    """
    bounds = closed_bounds(measurement)
    if bounds is None or not isinstance(faces, list):
        return {}
    lo, hi = bounds
    cx, cy = (lo[0]+hi[0])/2, (lo[1]+hi[1])/2
    width = hi[0]-lo[0]
    rail_width = next(float(r['value']) for r in SPEC
                      if r['model'] == part.block and r['dimension'] == 'WR')
    spec = {r['dimension']: float(r['value']) for r in spec_rows(part)}
    step = STEP_DEPTH[part.block[:3]]
    result = {}
    right = 0
    depths = []
    for label in ('T', 'T1'):
        if label not in spec:
            continue
        sides_drawn = (-1,) if label == 'T' else (-1, 1)
        groups = {(side, end): [] for side in sides_drawn for end in (-1, 1)}
        for face in faces:
            normal = face.get('plane_normal')
            point = face.get('centroid') or face.get('point')
            if (not normal or not point or abs(normal[2]+1) > 1e-4
                    or abs(normal[0]) > 1e-4 or abs(normal[1]) > 1e-4):
                continue
            x, y, z = point
            distance = abs(x-cx)
            if not lo[2]+.005 < z < hi[2]-.005:
                continue
            if abs(y-cy) > spec['L1']/2+.005:
                continue
            # The narrow outer land is T; the broad flange underside is T1.
            outer = distance > width/2-step-.005
            # The flange is outside the lower steel web. The tunnel roof
            # also faces down, but lies inside the rail width. Neither its
            # arbitrary surface point nor its height identifies a flange.
            if label == 'T1' and not (width+rail_width)/4-.005 < distance < width/2-step+.005:
                continue
            if (label == 'T') != outer:
                continue
            if label == 'T' and x > cx:
                right += 1
                continue
            sides = (-1, 1) if abs(x-cx) < .005 else ((-1,) if x < cx else (1,))
            ends = (-1, 1) if abs(y-cy) < .005 else ((-1,) if y < cy else (1,))
            for side in sides:
                for end in ends:
                    groups[side, end].append(hi[2]-z)
            if label == 'T':
                depths.append(2*(width/2-distance))     # the land's centroid lies half its depth inside the side
        if all(groups.values()):
            values = [v for group in groups.values() for v in group]
            result[label] = max(values, key=lambda v: abs(v-spec[label]))
            if label == 'T':
                result['step_depth'] = max(depths, key=lambda v: abs(v-step))
    if faces:
        result['right_steps'] = right
    return result


def block_hole_measurements(part, measurement, faces):
    """Measure the nominal mounting pattern, independently of design tables.

    Short S blocks have two holes; C blocks have four (pp.116–118).
    Split cylinder walls are consolidated before counting. No bore depth is
    inferred from the infinite cylinder's origin.
    """
    if not block_measurements(measurement):
        return {}
    cylinders = measured_cylinders(faces)
    expected_count = 2 if part.block[-2] == 'S' else 4
    if cylinders is not None:
        cylinders = [c for c in cylinders if abs(c['axis'][2]) > .999999
                     and abs(c['origin'][0]) > .005]
    if cylinders is None or len(cylinders) != expected_count:
        return {}
    if any(abs(c['axis'][2]) < .999999 for c in cylinders):
        return {}
    spec = {r['dimension']: float(r['value']) for r in spec_rows(part)
            if r['dimension'] in ('B', 'B1', 'C', 'hole_d')}
    bounds = measurement['bodies'][0]['bbox']
    center_x = sum((bounds['min'][0], bounds['max'][0]))/2
    center_y = sum((bounds['min'][1], bounds['max'][1]))/2
    # Check each expected quadrant separately; a bounding rectangle alone can
    # hide a missing corner or an interior hole.
    groups = {}
    for cylinder in cylinders:
        x, y, _ = cylinder['origin']
        side = -1 if x < center_x else 1
        end = 0 if expected_count == 2 else (-1 if y < center_y else 1)
        if (side, end) in groups:
            return {}
        groups[side, end] = cylinder
    if len({key[0] for key in groups}) != 2:
        return {}

    def worst(label, values):
        return max(values, key=lambda value: abs(value-spec[label]))

    result = {'hole_d': worst('hole_d', [2*c['radius'] for c in cylinders]),
              'B': worst('B', [2*abs(c['origin'][0]-center_x) for c in cylinders]),
              'B1': worst('B1', [min(c['origin'][0]-bounds['min'][0],
                                     bounds['max'][0]-c['origin'][0])
                                for c in cylinders])}
    if expected_count == 4:
        result['C'] = worst('C', [2*abs(c['origin'][1]-center_y) for c in cylinders])
    elif any(abs(c['origin'][1]-center_y) > .005 for c in cylinders):
        return {}
    return result


def block_port_measurements(part, measurement, faces):
    """Measure every cap feature from observed axes; retain the worst residual.

    H2 and H3 descend from the top datum, not the rail base (pp.116-118).
    K1 runs from the outer mounting row (C/2; center for SA/SB) to
    the vertical cap-port axis, as drawn on pp.116-118. A missing axis
    cannot be replaced by a cap bound or an end/side lubrication axis.
    Port diameters and depths are appearance only and are never checked.
    """
    bounds = closed_bounds(measurement)
    cylinders = measured_cylinders(faces)
    if bounds is None or cylinders is None:
        return {}
    lo, hi = bounds
    cx, cy = (lo[0]+hi[0])/2, (lo[1]+hi[1])/2
    spec = {r['dimension']: float(r['value']) for r in spec_rows(part)}
    groups = {'K1': [], 'K2': [], 'H2': [], 'H3': []}
    counts = {}
    for c in cylinders:
        x, y, z = c['origin']
        axis = c['axis']
        end = -1 if y < cy else 1
        if abs(axis[2]) > .999999 and abs(x-cx) < .005:
            key = ('top', end)
            groups['K1'].append(abs(y-cy)-spec.get('C', 0)/2)
        elif abs(axis[0]) > .999999:
            # Infinite X axes lose their X origin. Two opposing side pockets
            # share an axis and are consolidated by hole_cylinders.
            key = ('side', end)
            groups['K2'].append((lo[1]-y) if end < 0 else (y-hi[1]))
            groups['H3'].append(hi[2]-z)
        elif abs(axis[1]) > .999999 and abs(x-cx) < .005:
            # Opposing end pockets share an infinite Y axis. Finite probes
            # below establish that both cap mouths actually exist.
            key = ('end', 0)
            groups['H2'].append(hi[2]-z)
        else:
            continue
        counts[key] = counts.get(key, 0)+1
    result = {}
    for label, kind, keys in [('K1', 'top', (-1, 1)),
                              ('K2', 'side', (-1, 1)),
                              ('H3', 'side', (-1, 1)), ('H2', 'end', (0,))]:
        if all(counts.get((kind, k)) == 1 for k in keys) and groups[label]:
            result[label] = max(groups[label], key=lambda v: abs(v-spec[label]))
    return result


def block_port_commands(part, measurement, whole=None, selector=None):
    """Probe both ends and both sides with finite mouth-to-floor distances."""
    bounds = closed_bounds(measurement)
    if bounds is None:
        return []
    lo, hi = bounds
    cy = (lo[1]+hi[1])/2
    spec = {r['dimension']: float(r['value']) for r in spec_rows(part)}
    commands = []
    for end in (-1, 1):
        cap = None
        if whole is not None:
            name = selector+' cap'+('A' if end < 0 else 'B')
            cap = closed_bounds({'bodies': [b for b in whole['bodies'] if b.get('name') == name]})
            if cap is None:
                return []
        cap_lo, cap_hi = cap if cap else (lo, hi)
        seal_name = selector+' seal'+('A' if end < 0 else 'B') if whole else None
        seal = closed_bounds({'bodies': [b for b in whole['bodies'] if b.get('name') == seal_name]}) if whole else None
        y = (seal[1][1] if end < 0 else seal[0][1]) if seal else (cap_lo[1] if end < 0 else cap_hi[1])
        # A point on the annular end land and the pocket floor.
        pairs = [([1, y, hi[2]-spec['H2']],
                  [0, y-end*.8, hi[2]-spec['H2']])]
        for side in (-1, 1):
            x = cap_lo[0] if side == -1 else cap_hi[0]
            sy = (lo[1]-spec['K2']) if end < 0 else (hi[1]+spec['K2'])
            pairs.append(([x, sy+1, hi[2]-spec['H3']],
                          [x-side*.8, sy, hi[2]-spec['H3']]))
        ty = cy+end*(spec.get('C', 0)/2+spec['K1'])
        pairs.append(([1, ty, cap_hi[2]], [0, ty, cap_hi[2]-.8]))
        commands.extend({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': name if whole is not None else part.code, 'point': point} for point in pair]}}
                        for pair in pairs)
    return commands


def block_clearance_measurement(part, measurement, faces):
    """Outer sides against centered printed WR; the channel includes clearance."""
    bounds = closed_bounds(measurement)
    if bounds is None:
        return None
    lo, hi = bounds
    width = float(BLOCKS[part.block]['WR'])
    nominal = next(float(r['value']) for r in spec_rows(part) if r['dimension'] == 'N')
    return max((-width/2-lo[0], hi[0]-width/2), key=lambda v: abs(v-nominal))


def block_depth_commands(part, measurement, faces):
    """Measure blind nominal holes from the top land to the finite floor.

    Only QEH has a printed blind depth. Cylinder origins locate the hole
    axis, never its floor. Points select faces; SolidCraft supplies distance.
    Through holes have no floor and must not acquire an inferred depth.
    """
    spec = {r['dimension']: float(r['value']) for r in spec_rows(part)
            if r['dimension'] in ('hole_depth', 'hole_d')}
    if 'hole_depth' not in spec:
        return []
    actual = block_hole_measurements(part, measurement, faces)
    if not all(k in actual for k in ('B', 'B1', 'hole_d')):
        return []
    bounds = measurement['bodies'][0]['bbox']
    top = bounds['max'][2]
    center_x = (bounds['min'][0]+bounds['max'][0])/2
    commands = []
    for cylinder in measured_cylinders(faces):
        if abs(cylinder['axis'][2]) < .999999 or abs(cylinder['origin'][0]) < .005:
            continue
        x, y, _ = cylinder['origin']
        # The outward land lies halfway between the bore rim and block edge.
        edge = bounds['min'][0] if x < center_x else bounds['max'][0]
        sign = -1 if x < center_x else 1
        land_x = (x+sign*actual['hole_d']/2+edge)/2
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': part.code, 'point': [land_x, y, top]},
            {'type': 'face', 'body': part.code,
             'point': [x, y, top-spec['hole_depth']]}]}})
    return commands


def assembly_measurements(part, measurement):
    """Check the ordered number of bodies independently of the recipe.

    The rail is identified by the lowest Z bound. All blocks must be closed
    and disjoint in Y. Retain the worst residual so one correct block cannot
    hide an incorrect sibling. Finite hole and shoulder probes run separately.
    """
    bodies = [b for b in measurement.get('bodies', [])
              if not any(t in (b.get('name') or '') for t in (' cap', ' seal', ' nipple'))]
    if part.count < 1 or len(bodies) != part.count + 1:
        return {}
    bounds = [closed_bounds({'bodies': [body]}) for body in bodies]
    if any(bound is None for bound in bounds):
        return {}
    ordered = sorted(zip(bounds, bodies), key=lambda item: item[0][0][2])
    (rail_lo, rail_hi), rail = ordered[0]
    blocks = sorted(ordered[1:], key=lambda item: item[0][0][1])
    if rail_hi[2] >= min(bound[1][2] for bound, _ in blocks):
        return {}
    if any(a[0][1][1] >= b[0][0][1] for a, b in zip(blocks, blocks[1:])):
        return {}
    # The display arrangement is not a catalog dimension, but every block
    # must engage this rail. Compare observed bounds rather than reader tables.
    rail_center_x = (rail_lo[0] + rail_hi[0]) / 2
    for (lo, hi), _ in blocks:
        if lo[1] < rail_lo[1] or hi[1] > rail_hi[1]:
            return {}
        if abs((lo[0] + hi[0]) / 2 - rail_center_x) > .005:
            return {}
        if lo[0] > rail_lo[0] or hi[0] < rail_hi[0]:
            return {}
        if lo[2] >= rail_hi[2]:
            return {}
    actual = dict(WR=rail_hi[0]-rail_lo[0], HR=rail_hi[2]-rail_lo[2],
                  rail_length=rail_hi[1]-rail_lo[1])
    expected = {r['dimension']: float(r['value']) for r in spec_rows(part)
                if r['dimension'] in ('W', 'H', 'H1', 'L_max')}
    probes = [block_measurements({'bodies': [body]}) for _, body in blocks]
    for label, value in expected.items():
        actual[label] = max((probe[label] for probe in probes),
                            key=lambda observed: abs(observed-value))
    return actual


def assembly_components(part, measurement):
    """Return validated selector/body pairs for checking and offline diagnosis.

    Invalid or ambiguous engagement yields no selection. This shares the
    checker selection with diagnostics so display names cannot mask a drift.
    """
    if not assembly_measurements(part, measurement):
        return []
    rail, *blocks = sorted([b for b in measurement['bodies'] if not any(
        t in (b.get('name') or '') for t in (' cap', ' seal', ' nipple'))],
        key=lambda b: b['bbox']['min'][2])
    bodies = [rail, *sorted(blocks, key=lambda b: b['bbox']['min'][1])]
    return [('Rail' if index == 0 else f'Block{index}', body)
            for index, body in enumerate(bodies)]


def assembly_check(part, design, out):
    """Inspect each observed body by its recipe selector, including finite shoulders.

    Body order and display placement do not establish dimensions. A missing
    probe on either block remains unavailable; the other block cannot mask it.
    """
    measurement = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
    ], out, 'qe-assembly')[0]
    actual = assembly_measurements(part, measurement)
    if not actual:
        rows = evaluate(part, {})
        save_assembly_diagnostic(part, measurement, out, rows)
        return rows
    # Host display names can be absent, duplicated or replaced by ordering
    # codes. Recipe selectors are stable: Rail, then Block1..BlockN in Y order.
    selected = assembly_components(part, measurement)
    expected = {r['dimension']: float(r['value']) for r in spec_rows(part)}
    components = []
    for index, (selector, body) in enumerate(selected):
        component = replace(part, kind='rail' if index == 0 else 'block',
                            code=selector)
        # Assembly recipes explicitly name the rail Rail. The insertion host
        # can report ordering codes as display names for any component; face
        # selectors must use recipe names, including finite-depth probes.
        # check() uses independent catalog rows and finite face probes.
        observed = {}
        check(component, design, out, measurement={'bodies': [body]+[b for b in measurement['bodies'] if (b.get('name') or '').startswith(selector+' ')]}, measured=observed)
        components.append(observed)
    actual.update(components[0])
    # N spans the actual rail side and block side, not the offset channel.
    # Both envelopes have already passed assembly engagement validation.
    rail_lo, rail_hi = selected[0][1]['bbox']['min'], selected[0][1]['bbox']['max']
    for probe, (_, body) in zip(components[1:], selected[1:]):
        lo, hi = body['bbox']['min'], body['bbox']['max']
        probe['N'] = max((rail_lo[0]-lo[0], hi[0]-rail_hi[0]),
                         key=lambda value: abs(value-expected['N']))
    block_labels = {r['dimension'] for r in spec_rows(replace(part, kind='block'))}
    for label in block_labels:
        if all(probe.get(label) is not None for probe in components[1:]):
            actual[label] = max((probe[label] for probe in components[1:]),
                                key=lambda value: abs(value-expected[label]))
        else:
            actual.pop(label, None)
    # The side step has no printed label, so it is passed on by name: the block farthest from the drawing counts.
    for label, want in (('step_depth', STEP_DEPTH[part.block[:3]]), ('right_steps', 0)):
        values = [probe.get(label) for probe in components[1:]]
        actual[label] = None if None in values else max(values, key=lambda value: abs(value-want))
    rows = evaluate(part, actual)
    save_assembly_diagnostic(part, measurement, out, rows)
    return rows


def save_assembly_diagnostic(part, measurement, out, rows):
    """Attach selection and finite-probe evidence to each real assembly check.

    Read only this process's saved replies; missing replies stay unavailable.
    No extra host call is needed and no synthetic geometry is introduced.
    """
    from .diagnose_assembly import report
    folder = Path(out)
    if not folder.is_dir():
        return
    pid = os.getpid()
    faces = {}
    for selector, _ in assembly_components(part, measurement):
        name = "qe-rail" if selector == "Rail" else "qe-block"
        path = folder / f"{name}-{selector}.{pid}.measure.res.json"
        if path.exists():
            replies = json.loads(path.read_text())
            if len(replies) > 1:
                faces[selector] = replies[1]
    diagnostic = report(part.code, measurement, faces)
    depth = folder / f"qe-rail-depth-Rail.{pid}.measure.res.json"
    diagnostic["rail_depth_replies"] = json.loads(depth.read_text()) if depth.exists() else None
    diagnostic["rail_rows"] = [list(row) for row in rows.rows
                               if row[1] in RAIL_DIMENSIONS]
    path = folder / f"qe-assembly-diagnostic-{part.code}.{pid}.json"
    path.write_text(json.dumps(diagnostic, indent=2) + "\n")


def check(part, design, out, measurement=None, measured=None):
    if part.kind == 'assembly':
        return assembly_check(part, design, out)
    # Assembly components share a process and output directory. Preserve each
    # selector's requests and replies instead of overwriting the previous
    # block's inspection artifacts. Standalone filenames remain unchanged.
    def probe_name(name):
        if measurement is not None:
            return name + '-' + part.code
        return name

    if part.kind == 'block':
        result = run_measure(design, [
            {'command': 'inspect.measure', 'params': {}},
            {'command': 'model.faces', 'params': {'body': part.code if part.code.startswith('Block') else 'Block'}},
        ], out, probe_name('qe-block'))
        whole = measurement if measurement is not None else result[0]
        selector = part.code if part.code.startswith('Block') else 'Block'
        selected = [b for b in whole.get('bodies', []) if b.get('name') == selector]
        if not selected and len(whole.get('bodies', [])) == 1:
            selected = whole['bodies']
        observed = {'bodies': selected}
        actual = block_measurements(observed)
        actual.pop('L_max', None)
        actual.update(split_measurements(whole, selector, next(
            float(r['value']) for r in spec_rows(part) if r['dimension'] == 'L')))
        part = replace(part, code=selector)
        faces = inspected_faces(result[1])
        actual.update(block_hole_measurements(part, observed, faces))
        actual.update(block_step_measurements(part, observed, faces))
        ports = {}
        port_commands = []
        cap_values = []
        inspected_caps = 0
        for tag in ('A', 'B'):
            cap = selector+' cap'+tag
            if not any(b.get('name') == cap for b in whole.get('bodies', [])):
                continue
            reply = run_measure(design, [{'command': 'model.faces', 'params': {'body': cap}}],
                                out, probe_name('qe-cap-'+tag))[0]
            cap_faces = inspected_faces(reply)
            if cap_faces is not None:
                cap_values.extend(cap_faces)
                inspected_caps += 1
        ports = block_port_measurements(part, observed, cap_values) if inspected_caps == 2 else {}
        port_commands = block_port_commands(part, observed, whole, selector)
        if port_commands and ports:
            replies = run_measure(design, port_commands, out, probe_name('qe-block-ports'))
            # Every mouth must exist. Approximate depth is only a topology
            # witness, never a catalog dimension row.
            for label, indices in [('H2', (0, 4)), ('H3', (1, 2, 5, 6)),
                                   ('K2', (1, 2, 5, 6)), ('K1', (3, 7))]:
                if len(replies) != 8:
                    continue
                witness = measured_depth([replies[i] for i in indices], len(indices), .8)
                if label == 'K1':
                    # The cap roof can truncate the unprinted top-pocket depth.
                    # Both finite probes must still find distinct mouth/floor
                    # faces; K1 itself is measured from C/2 by the Z axes.
                    depths = [measured_depth([replies[i]], 1, .8) for i in indices]
                    present = all(d is not None and d > .005 for d in depths)
                else:
                    present = witness is not None and abs(witness-.8) <= .005
                if present and label in ports:
                    actual[label] = ports[label]
        actual['N'] = block_clearance_measurement(part, observed, faces)
        commands = block_depth_commands(part, observed, faces)
        if commands:
            depths = run_measure(design, commands, out, probe_name('qe-block-depth'))
            expected = next(float(r['value']) for r in spec_rows(part)
                            if r['dimension'] == 'hole_depth')
            actual['hole_depth'] = measured_depth(depths, len(commands), expected)
        if measured is not None:
            measured.update(actual)
        return evaluate(part, actual)
    result = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}},
        {'command': 'model.faces', 'params': {'body': part.code}},
    ], out, probe_name('qe-rail'))
    faces = inspected_faces(result[1])
    observed = measurement if measurement is not None else result[0]
    diagnostic = {}
    actual = rail_measurements(part, observed, faces, diagnostic)
    if diagnostic['rejection'] is not None:
        actual['rail_inspection_error'] = diagnostic['rejection']
    commands = depth_commands(part, observed, faces)
    if commands:
        depths = run_measure(design, commands, out, probe_name('qe-rail-depth'))
        expected = next(float(r['value']) for r in spec_rows(part)
                        if r['dimension'] == 'h')
        actual['h'] = measured_depth(depths, len(commands), expected)
        if actual['h'] is None:
            actual['rail_inspection_error'] = (
                'Counterbore shoulder inspection did not return one finite '
                'nonnegative distance per mounting station.')
    if measured is not None:
        measured.update(actual)
    return evaluate(part, actual)
