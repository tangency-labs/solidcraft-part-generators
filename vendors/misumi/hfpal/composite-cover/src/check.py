"""Measure the standard rectangle itself, independently of recipe parameters.

A: left and right outer end planes along X. B: front and back outer side
planes along Y. T: bottom and top broad planes along Z. The lower left bottom
corner is the datum. No supported part has a one-sided geometric feature.
"""
from runtime.check import GAP, Rows, run_measure


def evaluate(part, measurement, faces):
    rows = Rows()
    src = f'{part.source} 2019 US p.{part.page}'
    bodies = measurement.get('bodies', [])
    rows.eq('one closed body', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, src)
    box = bodies[0].get('bbox', {}) if len(bodies) == 1 else {}
    lo, hi = box.get('min'), box.get('max')
    dims = [hi[i] - lo[i] for i in range(3)] if lo and hi else [None] * 3
    planes = [f for f in faces if f.get('surface_type') == 'plane']
    rows.eq('rectangular boundary faces', 6, len(faces), src)
    rows.eq('flat boundary faces', 6, len(planes), src)
    for axis, letter, wanted, tolerance in ((0, 'A', part.A, part.ab_tol), (1, 'B', part.B, part.ab_tol), (2, 'T', part.T, part.t_tol if part.t_tol is not None else 1e-5)):
        rows.num(letter + ' outer face separation', wanted, dims[axis], tolerance, src)
        # Limit each search to this feature's own outer face and its rectangular region.
        for sign, position, name in ((-1, 0, ('left', 'front', 'bottom')[axis]), (1, wanted, ('right', 'back', 'top')[axis])):
            found = []
            for face in planes:
                n, c = face.get('plane_normal'), face.get('centroid')
                if not n or not c or sign * n[axis] < .999999:
                    continue
                if any(abs(n[j]) > 1e-6 for j in range(3) if j != axis):
                    continue
                extents = (part.A, part.B, part.T)
                if not all(-.005 <= c[j] <= extents[j] + .005 for j in range(3) if j != axis):
                    continue
                found.append(round(c[axis], 6) + 0.0)
            rows.num(letter + ' ' + name + ' face position', position, found[0] if len(found) == 1 else None, .005 if sign < 0 else tolerance, src,
                     'datum position; the reflected solid must not extend behind the datum')
    if part.t_tol is None:
        rows.rows.append((GAP, 'HFPSLW thickness tolerance conflict', '+/-0.3 / +/-0.5 mm', '-', '', src,
                          'p.3036 accuracy and p.3037 characteristic tables disagree; neither tolerance is checked. T is nominal 5 mm.'))
    rows.rows.append((GAP, 'finish and internal material structure', 'metadata', '-', '', src,
                      'not geometry; never checked; no finish side is invented'))
    return rows


def check(part, design, out):
    result = run_measure(design, [{'command': 'inspect.measure', 'params': {}},
                                  {'command': 'model.faces', 'params': {'body': part.code}}], out, 'standard-rectangle')
    reply = result[1][0] if isinstance(result[1], list) else result[1]
    return evaluate(part, result[0], reply.get('faces', []))
