"""Independent envelope, bore and retaining-groove checks; remaining gaps are explicit."""
import math
from runtime.check import Rows, run_measure, hole_cylinders
from .bushing import read, TYPES

TOLERANCES = {r["key"]: r for r in read("tolerances")}
ACCURACY = {r["key"]: r for r in read("accuracy")}
MATERIALS = {r["key"]: r for r in read("materials")}
RATINGS = {r["key"]: r for r in read("ratings")}


def dimension(rows, part, name, key, actual):
    """Check the model against the printed NOMINAL with a small modeling tolerance.

    The printed unilateral band (data/tolerances.csv, -minus/+0) describes what
    the manufacturer may deliver; the nominal solid is built at the printed
    nominal, so the band is named in the note and not tested.
    """
    nominal = float(part.spec[key])
    band = key + "_minus"
    if key == "outer_d" and TYPES[part.part_type]["finish"] != "NONE":
        band = "outer_d_treated_minus"
    minus = float(TOLERANCES[part.size].get(band) or 0)
    note = (f"Printed nominal {nominal:g} mm; printed deviations -{minus:g}/+0 mm "
            "describe the manufactured part and are not checked against the nominal model"
            if minus else "")
    rows.num(name, nominal, actual, .005, "S1 p.375", note)


def sleeve_volume(spec):
    """Exact volume of the declared simplified sleeve, including outer end rounds.

    This is a geometry consistency check, not a mass or full-bearing check.
    All inputs come from the independently read catalog rows. Catalog dashes
    for absent grooves are tested before using root or width values.
    """
    outside, bore, length = (float(spec[k]) for k in
                             ('outer_d', 'shaft_d', 'length'))
    volume = math.pi / 4 * (outside**2 - bore**2) * length
    width = float(spec['groove_w'])
    if width:
        root = float(spec['groove_d'])
        volume -= math.pi / 4 * (outside**2 - root**2) * 2 * width
    radius = float(spec["end_r"])
    # Two revolved quarter-circle corners. Integrate 2*pi*(R-t) over
    # the removed corner, rather than treating it as a cylindrical chamfer.
    area = radius**2 * (1-math.pi/4)
    moment = radius**3 * (5/6-math.pi/4)
    volume -= 4*math.pi*(outside/2*area-moment)
    return volume


def end_round_radii(reply, length, outside_radius):
    """Recover the two meridian seam radii from native edge samples.

    Circumferential edges lie in constant-X planes and are excluded. No
    expected radius enters selection or the three-point circle calculation.
    Kernels that omit torus seams cannot certify this dimension.
    """
    ends = [[], []]
    if outside_radius is None:
        return [None, None]
    for edge in reply.get('edges', []):
        points = [edge.get(key) for key in ('start', 'mid', 'end')]
        if any(point is None for point in points):
            continue
        a, m, b = points
        if max(p[0] for p in points)-min(p[0] for p in points) < 1e-7:
            continue
        u = [m[i]-a[i] for i in range(3)]
        v = [b[i]-a[i] for i in range(3)]
        cross = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2],
                 u[0]*v[1]-u[1]*v[0]]
        area2 = math.sqrt(sum(c*c for c in cross))
        if area2 < 1e-10:
            continue  # Straight axial edges do not measure a round.
        radius = math.dist(a, m)*math.dist(m, b)*math.dist(b, a)/(2*area2)
        # Require the sampled curve and its native length to describe a
        # quarter circle; three points alone cannot establish circularity.
        if abs(edge.get('length', -1)-math.pi*radius/2) > 1e-7*max(1, radius):
            continue
        if abs(math.dist(a, b)-math.sqrt(2)*radius) > 1e-7*max(1, radius):
            continue
        radial = [math.hypot(p[1], p[2]) for p in (a, b)]
        if abs(max(radial)-outside_radius) > 1e-6:
            continue
        if abs(abs(radial[1]-radial[0])-radius) > 1e-6:
            continue
        # A round seam touches its end plane. Interior curved edges cannot
        # substitute for either of the two exterior end corners.
        for index, datum in enumerate((0, length)):
            if min(abs(p[0]-datum) for p in (a, b)) < 1e-6:
                ends[index].append(radius)
    # Multiple inconsistent seams are ambiguous, rather than a licence to
    # choose whichever radius happens to match the catalog.
    return [sum(values)/len(values) if values and max(values)-min(values) < 1e-6
            else None for values in ends]


def check(part, design, out):
    if part.design_name in ("round_flange", "square_flange"):
        from .flange_check import check as flange_check
        return flange_check(part, design, out, run_measure)
    if part.design_name == "compact":
        from .compact_check import check as compact_check
        return compact_check(part, design, out, run_measure)
    if part.design_name == "short":
        from .short_check import check as short_check
        return short_check(part, design, out, run_measure)
    commands = [{'command':'inspect.measure','params':{}},
                {'command':'model.faces','params':{'body':part.code}},
                {'command':'model.edges','params':{'body':part.code}}]
    # Probe the four annular groove walls midway between the root and outside.
    # Points select faces; inspect.measure returns their independently measured
    # separation rather than a distance calculated from these coordinates.
    if float(part.spec['groove_w']):
        length, span, width = (float(part.spec[k]) for k in
                               ('length', 'groove_span', 'groove_w'))
        radial = (float(part.spec['groove_d']) + float(part.spec['outer_d'])) / 4
        first, last = (length-span)/2, (length+span)/2
        for a, b in ((first-width, first), (last, last+width), (first, last)):
            commands.append({'command': 'inspect.measure', 'params': {'items': [
                {'type': 'face', 'body': part.code, 'point': [a, radial, 0]},
                {'type': 'face', 'body': part.code, 'point': [b, radial, 0]}]}})
        # Select inside the rounded end rim, not the former sharp corner.
        end_probe = (float(part.spec['shaft_d'])/2 +
                     float(part.spec['outer_d'])/2-float(part.spec['end_r']))/2
        # An end-annulus point outside the bore selects the first end face.
        # Width and spacing alone do not locate the pair along the sleeve.
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': part.code, 'point': [0, end_probe, 0]},
            {'type': 'face', 'body': part.code, 'point': [first-width, radial, 0]}]}})
    result = run_measure(design, commands, out, part.design_name)
    measurement, faces = result[:2]
    faces = faces['faces'] if isinstance(faces, dict) else faces[0]['faces']
    rows = Rows()
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, 'S1 p.375')
    body = bodies[0] if bodies else {}
    bounds = body.get('bbox', {})
    lo, hi = bounds.get('min'), bounds.get('max')
    # Length alone permits an otherwise correct sleeve translated along X.
    # The proof section and face probes require the first end at X=0.
    rows.num('first end axial datum', 0, lo[0] if lo else None,
             .005, 'S1 p.375', 'Recipe datum for the catalog length and groove probes')
    # An envelope can have the right diameter while its center is displaced
    # from the shaft datum. Check both transverse centers independently of
    # the cylindrical-face selection used to measure the bore.
    for axis, label in ((1, 'Y'), (2, 'Z')):
        center = (lo[axis] + hi[axis])/2 if lo and hi else None
        rows.num('outside center ' + label, 0, center, .005, 'S1 p.375',
                 'Nominal sleeve datum; physical eccentricity remains a declared GAP.')
    rows.num('simplified sleeve volume', sleeve_volume(part.spec),
             body.get('volume_mm3'), .002, 'S1 p.375',
             'Exact annular sleeve less two retaining grooves and outer end rounds; excludes '
             'seals and rolling elements. Geometry consistency only; not a mass check.')
    for axis, key in ((0,'length'),(1,'outer_d'),(2,'outer_d')):
        dimension(rows, part, key+str(axis), key, hi[axis]-lo[axis] if lo and hi else None)
    # The helper groups cylindrical surfaces, including the outside of the sleeve.
    # Select the innermost coaxial wall without using the expected shaft diameter.
    # Test each cylinder's axis at both end planes. An X component near one
    # alone admits a tilted bore (up to 2.56 degrees at the old .999 cutoff).
    # The .005 mm allowance is a numerical datum check for this nominal recipe,
    # not a claim to certify the catalog's physical bearing eccentricity.
    length = float(part.spec['length'])
    def on_sleeve_axis(cylinder):
        axis, origin = cylinder['axis'], cylinder['origin']
        if abs(axis[0]) < 1e-12:
            return False
        for end in (0, length):
            travel = (end-origin[0])/axis[0]
            offset = math.hypot(origin[1]+travel*axis[1],
                                origin[2]+travel*axis[2])
            if offset > .005:
                return False
        return True

    cylinders = [h for h in hole_cylinders(faces) if on_sleeve_axis(h)]
    radii = sorted(h['radius'] for h in cylinders)
    bore = 2*radii[0] if len(radii) >= 2 else None
    dimension(rows, part, 'shaft bore', 'shaft_d', bore)
    if float(part.spec['groove_w']):
        # Root diameter is the intermediate coaxial cylinder, independent of
        # the expected root value.
        root_d = 2*radii[1] if len(radii) == 3 else None
        rows.num('groove_d', float(part.spec['groove_d']), root_d, .005, 'S1 p.375')
        distances = [r.get('distance_mm') for r in result[3:]]
        for index, (name, key) in enumerate((('groove_w first', 'groove_w'),
                                             ('groove_w last', 'groove_w'),
                                             ('groove_span', 'groove_span'))):
            dimension(rows, part, name, key,
                      distances[index] if index < len(distances) else None)
        expected_land = (float(part.spec['length']) - float(part.spec['groove_span']))/2 - float(part.spec['groove_w'])
        # The face-to-face measurement is the shortest distance between the two
        # BOUNDED faces. The flat end face stops at radius D/2-R (the round
        # starts there); the groove wall starts at the root radius. When the
        # round is deeper than the groove the two annuli do not overlap
        # radially, so the measured distance is the diagonal across that gap.
        # The printed axial land (L-B)/2-W is unchanged: this only states what
        # the measurement returns for the printed dimensions.
        gap = max(0.0, float(part.spec['groove_d'])/2 -
                  (float(part.spec['outer_d'])/2 - float(part.spec['end_r'])))
        rows.num('groove_first_end_land', math.hypot(expected_land, gap),
                 distances[3] if len(distances) > 3 else None, .005, 'S1 p.375',
                 'Nominal layout consistency: centered groove pair gives axial land (L-B)/2-W; '
                 'derived from printed dimensions, not an additional catalog tolerance. '
                 'Measured as the shortest distance between the end face and the groove wall, '
                 'so it includes the radial gap left by an end round deeper than the groove.')
    radii_at_ends = end_round_radii(result[2], float(part.spec['length']),
                                    (hi[1]-lo[1])/2 if lo and hi else None)
    for label, radius in zip(('first', 'last'), radii_at_ends):
        if radius is not None:
            rows.num('end_r ' + label, float(part.spec['end_r']), radius,
                     .005, 'S1 p.375', 'Radius from native meridian seam edge samples.')
    if all(radius is not None for radius in radii_at_ends):
        rows.num('end_r', float(part.spec['end_r']), max(radii_at_ends),
                 .005, 'S1 p.375', 'Both end rounds checked independently above.')
    else:
        rows.rows.append(('GAP', 'end_r', f"{float(part.spec['end_r']):.4g}",
                          '-', '', 'S1 p.375', 'DECLARED GAP: Outer end rounds '
                          'require meridian seam edges at both ends; native edge inventory is incomplete.'))
    for key, reason in (
            ('mass_g', 'No cited material density; internal rolling elements and seals are omitted.'),):
        # No independent measurement exists for these dimensions. Rows.gap treats
        # None as a failed measurement, so record an explicit declaration rather
        # than substituting volume (mm3) for a length (mm) or mass (g).
        rows.rows.append(('GAP', key, f"{float(part.spec[key]):.4g}", '-', '',
                          'S1 p.375', 'DECLARED GAP: ' + reason))
    for key in ('dynamic_n', 'static_n', 'static_moment_nm'):
        value = RATINGS[part.size][key]
        if value:
            rows.rows.append(('GAP', key, value, '-', '', 'S1 p.375',
                              'DECLARED GAP: Load ratings require physical testing; not inferred from geometry.'))
    for key, reason in (
            ('eccentricity_max', 'Physical bearing accuracy is not established by the nominal sleeve and bore.'),
            ('ball_rows', 'Internal rolling elements are not modeled.')):
        rows.rows.append(('GAP', key, ACCURACY[part.size][key], '-', '',
                          'S1 p.375', 'DECLARED GAP: ' + reason))
    if TYPES[part.part_type]['finish'] != 'NONE':
        rows.rows.append(('GAP', 'finish', TYPES[part.part_type]['finish'], '-', '',
                          'S1 p.375', 'DECLARED GAP: Surface treatment requires material certification.'))
    for key, value in MATERIALS[part.part_type].items():
        if key.startswith('seal_') and float(part.spec['shaft_d']) <= 4:
            continue  # Page 375: no seals for any type at shaft sizes 3 and 4.
        if key not in ('key', 'source', 'page', 'status') and value:
            rows.rows.append(('GAP', key, value, '-', '', 'S1 p.375',
                              'DECLARED GAP: Material certification and operating limits cannot be established from the simplified solid.'))
    return rows
