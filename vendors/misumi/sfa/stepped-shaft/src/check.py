"""Spec check of an inserted shaft against the printed 2019 US values, read from data/ (never from the design tables).

Every length is the distance between two flat faces that the printed extension lines touch, and every diameter comes from the area of such
a face, so a value that drives the wrong feature fails its own row:
  stepped (pp.246, 250, 254)   end -F, shoulder 0, shoulder or end L, end L + T
  grooved (p.272)              end -N, groove walls -M and 0, groove walls L and L + M, end L + N; the root d is the hole of a wall ring
"""
from math import pi, sqrt

from runtime.check import GAP, Rows, run_measure

from .shaft import RULES, THREADS, TOLERANCES


def declared(rows, name, spec, got, src, why):
    """A printed value the nominal model does not show: a GAP row, never a pass. The needed geometry has rows of its own."""
    rows.rows.append((GAP, name, f'{float(spec):.4g}', '-' if got is None else f'{got:.4f}', '', src, 'DECLARED GAP: ' + why))


def disk(outer, inner=0):
    return pi * (outer ** 2 - inner ** 2) / 4


def flat_faces(faces, sign):
    """[(x, area)] of the flat faces across the shaft axis that look to -X (sign -1) or +X (sign 1)."""
    return [(f['centroid'][0], f['area']) for f in faces
            if f.get('plane_normal') and f.get('centroid') and f.get('area') is not None and f['plane_normal'][0] * sign > .999999]


def nearest(faces, sign, x, area):
    """The face closest to x; of two at the same x, the one closest to the expected area. (None, None) without one."""
    found = flat_faces(faces, sign)
    return min(found, key=lambda f: (round(abs(f[0] - x), 3), abs(f[1] - area))) if found else (None, None)


def minus(a, b):
    return None if a is None or b is None else a - b


def hole(outer, area):
    """Diameter of the hole that leaves this ring area inside the outer diameter."""
    if outer is None or area is None:
        return None
    left = outer ** 2 - 4 * area / pi
    return sqrt(left) if left > 1e-6 else 0


def along_shaft(threads):
    """[(name, first x, last x)]. SolidCraft gives start and end along the thread's own axis, counted from its axis point."""
    out = []
    for thread in threads:
        axis, at = thread['axis'], thread['axis_point']
        if abs(abs(axis[0]) - 1) < 1e-9:
            out.append((thread.get('designation'), *sorted(at[0] + axis[0] * thread[key] for key in ('start', 'end'))))
    return out


def evaluate(part, measurement, faces, threads=()):
    rows = Rows()
    row = part.row
    src = f"{row['source']} US p.{row['page']}"
    bodies = measurement.get('bodies', [])
    rows.eq('one closed shaft', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    body = bodies[0] if bodies else {}
    low, high = (body.get('bbox', {}).get(k) or [None] * 3 for k in ('min', 'max'))
    across = minus(high[1], low[1])
    rows.num('D diameter (Y)', part.d, across, .002, src, 'nominal model')
    rows.num('D diameter (Z)', part.d, minus(high[2], low[2]), .002, src, 'nominal model')
    for axis in (1, 2):
        rows.num('shaft axis ' + 'XYZ'[axis], 0, None if low[axis] is None else (low[axis] + high[axis]) / 2, .002, 'recipe convention')
    rows.num('overall length', part.x_max - part.x_min, minus(high[0], low[0]), .002, src,
             ('L + N' if part.nwc else 'L + 2 x N') if part.grooved else 'Y = F + L + T')
    rows.num('left end', part.x_min, low[0], .002, 'recipe convention: L starts at x = 0')
    volume = grooved_rows(rows, part, faces, across, src) if part.grooved else stepped_rows(rows, part, faces, across, src)
    volume -= thread_rows(rows, part, faces, threads, src)
    rows.num('volume', volume, body.get('volume_mm3'), volume * 1e-6, 'derived from the printed lengths and diameters',
             'pilot bores included; no chamfer or corner radius')
    band = TOLERANCES[str(part.d)]
    for label in ('upper', 'lower'):
        declared(rows, f'D {part.tolerance} {label} limit', part.d + float(band[f'{part.tolerance}_{label}']), across,
                 f"{band['source']} US p.{band['page']}", 'the model has the nominal diameter')
    declared(rows, 'end chamfer C, at most', row['c_max'], None, src, 'only an upper limit is printed; no chamfer is modeled')
    return rows


def length_rows(rows, part, length, src):
    if part.lkc:
        band = .03 if part.length < 200 else .05 if part.length < 500 else .1
        rows.num('L (LKC)', part.length, length, band, src + ' and the page after it')
    rows.num('L nominal', part.length, length, .002, src)
    if not part.lkc:
        declared(rows, 'general L tolerance', part.length, length, src + ' referring to p.198', 'not modeled')


def stepped_rows(rows, part, faces, across, src):
    """F, L, T and P from the end faces and shoulders. Returns the volume without bores."""
    left = pilot(part.m)[0]
    right = pilot(part.right_thread)[0]
    end = nearest(faces, -1, -part.f, disk(part.p, left))
    shoulder = nearest(faces, -1, 0, disk(part.d, part.p))
    rows.num('F left step length', part.f, minus(shoulder[0], end[0]), .002, src, 'end face to shoulder')
    step = hole(across, shoulder[1])
    rows.num('P left step diameter', part.p, step, .002, src, 'inner edge of the shoulder')
    rows.num('left end face area', disk(part.p, left), end[1], .01, src, 'step diameter less the pilot bore')
    if part.t:
        far = nearest(faces, 1, part.length, disk(part.d, part.p))
        tip = nearest(faces, 1, part.length + part.t, disk(part.p, right))
        rows.num('T right step length', part.t, minus(tip[0], far[0]), .002, src, 'shoulder to end face')
        rows.num('P right step diameter', part.p, hole(across, far[1]), .002, src, 'inner edge of the shoulder')
        rows.num('right end face area', disk(part.p, right), tip[1], .01, src, 'step diameter less the pilot bore')
    else:
        far = nearest(faces, 1, part.length, disk(part.d, right))
        rows.num('right end face area', disk(part.d, right), far[1], .01, src, 'D less the pilot bore')
    length_rows(rows, part, minus(far[0], shoulder[0]), src)
    declared(rows, 'P g6 tolerance', part.p, step, src, 'the drawing prints P g6; the model has the nominal diameter')
    declared(rows, 'corner radius R, at most', part.row['r_max'], None, src, 'only an upper limit is printed; the corner is modeled sharp')
    if part.family in ('A', 'NA') and part.d - part.p <= RULES['step_chamfer_gap']:
        declared(rows, 'stepped section chamfer C, at most', RULES['step_chamfer'], None, src,
                 'printed for D - P of 4 or less; only an upper limit, no chamfer is modeled')
    for label in ('concentricity', 'perpendicularity'):
        declared(rows, 'step ' + label, RULES[label], None, src, 'a manufacturing tolerance, not modeled')
    return disk(part.d) * part.length + disk(part.p) * (part.f + part.t)


def grooved_rows(rows, part, faces, across, src):
    """N, M, d and L from the end faces and groove walls. Returns the volume."""
    n, m, root = (float(part.row[k]) for k in ('end_n', 'groove_m', 'root_d'))
    full, wall = disk(part.d), disk(part.d, root)
    sides = [('left', -1, 0)] + ([] if part.nwc else [('right', 1, part.length)])
    inner = {}
    for name, out, at in sides:
        end = nearest(faces, out, at + out * n, full)
        far = nearest(faces, -out, at + out * m, wall)          # the outer wall looks back into the groove
        near = inner[name] = nearest(faces, out, at, wall)      # the inner wall looks to the shaft end
        rows.num(f'N {name}, end face to inner groove wall', n, minus(end[0], near[0]) and out * (end[0] - near[0]), .002, src)
        rows.num(f'M {name} groove width', m, minus(far[0], near[0]) and out * (far[0] - near[0]), .002, src, 'inner wall to outer wall')
        rows.num(f'd {name} groove root diameter', root, hole(across, near[1]), .002, src, 'inner edge of the inner wall')
        rows.num(f'd {name} groove root diameter, outer wall', root, hole(across, far[1]), .002, src)
        rows.num(f'{name} end face area', full, end[1], .01, src)
        for key, value, limits in (('M', m, ('m_upper', 'm_lower')), ('d', root, ('d_upper', 'd_lower'))):
            for label in limits:
                declared(rows, f'{key} {name} {label[2:]} limit', value + float(part.row[label]), None, src, 'the model has the nominal groove')
    if part.nwc:
        inner['right'] = nearest(faces, 1, part.length, full)
        rows.num('right end face area', full, inner['right'][1], .01, src, 'NWC: no groove at this end')
        rows.eq('groove walls', 2, sum(abs(area - wall) < .01 for sign in (-1, 1) for _, area in flat_faces(faces, sign)), src)
    length_rows(rows, part, minus(inner['right'][0], inner['left'][0]), src)
    cut = len(sides) * (full - disk(root)) * m
    return full * (part.x_max - part.x_min) - cut


def pilot(thread):
    """(bore diameter, bore depth) of a tapped end; no bore for thread 0."""
    if not thread:
        return 0, 0
    return float(THREADS[str(thread)]['pilot']), float(RULES['pilot_depth']) * thread


def thread_rows(rows, part, faces, threads, src):
    """The threads and their bores. Returns the bore volume."""
    placed, volume = along_shaft(threads), 0
    ends = [('left M', part.m, -1, part.x_min), ('right N' if part.n else 'right M', part.right_thread, 1, part.x_max)]
    for name, size, out, at in ends:
        if not size:
            continue
        bore, depth = pilot(size)
        volume += disk(bore) * depth
        thread = THREADS[str(size)]
        bottom = nearest(faces, out, at - out * depth, disk(bore))
        rows.num(f'{name}{size} pilot bore diameter', bore, None if bottom[1] is None else sqrt(4 * bottom[1] / pi), .002,
                 f"{thread['source']} US p.{thread['page']} coarse pitch", 'derived: size less pitch, as a drill size')
        declared(rows, f'{name}{size} pilot bore depth', depth, minus(at, bottom[0]) and out * (at - bottom[0]), src,
                 'not printed; flat bottom at M x 2.5 (appearance, approximate)')
        mine = [t for t in placed if t[0] == f'M{size}' and abs((t[1] if out < 0 else t[2]) - at) < .01]
        rows.eq(f'{name}{size} thread starts at the end face', 1, len(mine), src)
        rows.num(f'{name}{size} effective thread length', size * float(RULES['thread_depth']), mine[0][2] - mine[0][1] if mine else None, .01, src,
                 'printed as twice the thread size')
    rows.eq('threads', sum(1 for e in ends if e[1]), len(threads), src)
    return volume


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}},
                {'command': 'model.threads', 'params': {}}]
    measured, found, threads = run_measure(design, commands, out, 'stepped-shaft')
    faces = found['faces'] if isinstance(found, dict) else found[0]['faces']
    return evaluate(part, measured, faces, threads['threads'])
