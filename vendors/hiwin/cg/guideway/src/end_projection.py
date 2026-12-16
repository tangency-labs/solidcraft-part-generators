"""Local end-view overlays from measured edges of every inserted body.

Unlike a section, an orthographic projection includes end caps and ports.
All edges are drawn, including hidden edges; this is a diagnostic wireframe,
not a silhouette or a drawing-match claim. Source-bearing SVGs stay local.
PDF imports are lazy so offline checker tests need only the standard library.
"""
import math
from pathlib import Path
from .guideway import parse
from .proof import BLOCK_DRAWINGS, DRAWINGS, TOP_DRAWINGS


def sample(edge):
    """Sample a measured line or circular edge in its own 3D plane."""
    from runtime.proof.section import Edge
    a, b, m = (edge[key] for key in ('start', 'end', 'mid'))
    sub = lambda p, q: [x-y for x, y in zip(p, q)]
    dot = lambda p, q: sum(x*y for x, y in zip(p, q))
    if abs(math.dist(a, b)-edge['length']) < 1e-8:
        return [a, b]
    chord = sub(m, a)
    norm = math.sqrt(dot(chord, chord))
    if norm < 1e-12:
        raise ValueError('Curved edge has no distinct midpoint')
    u = [x/norm for x in chord]
    ab = sub(b, a)
    v = [x-dot(ab, u)*y for x, y in zip(ab, u)]
    if math.dist(a, b) < 1e-9:
        axis = edge.get('axis')
        if axis is None:
            raise ValueError('Full circle requires a measured axis')
        v = [axis[1]*u[2]-axis[2]*u[1], axis[2]*u[0]-axis[0]*u[2],
             axis[0]*u[1]-axis[1]*u[0]]
    norm = math.sqrt(dot(v, v))
    if norm < 1e-12:
        raise ValueError('Curved edge has no measured plane')
    v = [x/norm for x in v]
    flat = lambda p: (dot(sub(p, a), u), dot(sub(p, a), v))
    arc = Edge((0, 0), flat(b), flat(m))
    if abs(arc.length()-edge['length']) > 1e-6*max(1, edge['length']):
        raise ValueError('Measured edge is not a circular arc')
    return [[a[k]+arc.point(i/128)[0]*u[k]+arc.point(i/128)[1]*v[k]
             for k in range(3)] for i in range(129)]


def body_names(measurement):
    """Require unique measured identities before requesting or projecting edges."""
    bodies = measurement.get('bodies', [])
    if not bodies:
        raise ValueError('End projection requires measured bodies')
    names = [body.get('name') for body in bodies]
    if (not all(isinstance(name, str) and name.strip() for name in names)
            or len(set(names)) != len(names)):
        raise ValueError('End projection requires unique, nonempty body names')
    return names


def project(measurement, geometry):
    """Require one model.edges reply per measured body; project X/Z unchanged.

    geometry maps inspect.measure body names to their model.edges replies.
    No catalog dimension supplies any of the projected coordinates.
    """
    names = body_names(measurement)
    result = {}
    for name in names:
        reply = geometry.get(name, {})
        # Match the checker's handling of per-command body reply wrappers.
        if isinstance(reply, list) and len(reply) == 1:
            reply = reply[0]
        if not isinstance(reply, dict) or not reply.get('edges'):
            raise ValueError(f'Missing measured edges for body {name}')
        result[name] = [[(p[0], p[2]) for p in sample(edge)] for edge in reply['edges']]
    return result


def write_overlay(code, measurement, geometry, pdf, output):
    """Write a local SVG using the full catalog PDF and all measured bodies.

    Call after insertion with inspect.measure and model.edges for each body.
    output must be a local proof directory: the SVG includes catalog vectors.
    Block-only views omit the rail that the source also draws, explicitly.
    """
    from runtime.proof import drawing as dr
    part = parse(code)
    if part.kind == 'rail':
        spec = (DRAWINGS if part.mounting == 'T' else TOP_DRAWINGS)[str(part.size)]
    else:
        spec = BLOCK_DRAWINGS[part.model]
    source = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'])
    projected = project(measurement, geometry)
    from runtime.proof.drawing import bezier
    catalog = [points if kind == 'l' else [bezier(points, i/128) for i in range(129)]
               for kind, points in source['segments']]
    model = [points for body in projected.values() for points in body]
    points = [p for line in catalog+model for p in line]
    x0, x1 = min(p[0] for p in points)-1, max(p[0] for p in points)+1
    z0, z1 = min(p[1] for p in points)-1, max(p[1] for p in points)+1
    ratio = source['scale_x_vs_y']
    half = source['stroke_mm']/2
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {-z1} {x1-x0} {z1-z0}">',
             '<title>End projection: all measured bodies and all edges, including hidden edges</title>',
             f'<desc>Scale x/y {ratio:.6f}; half-stroke uncertainty {half:.6f} mm. '
             'Mean isotropic scale; no stretching, back-solving or drawing-match claim. '
             'Block-only models omit the rail drawn in the source.</desc>']
    for paths, color in ((catalog, '#555'), (model, '#d23')):
        for path in paths:
            coords = ' '.join(f'{x:.6f},{-z:.6f}' for x, z in path)
            lines.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="0.12"/>')
    lines.append('</svg>')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    destination = output / f'{code}-end.svg'
    destination.write_text('\n'.join(lines)+'\n')
    return destination


def write_from_build(build, pdf, output):
    """Collect every body's edges from an existing proof build, then overlay.

    The shared build record contains edges only for its first body. Query the
    inserted host for all body names in its measured reply instead of reusing
    that incomplete edge set. No design table supplies geometry.
    """
    from runtime.check import run_measure
    names = body_names(build['measure'])
    commands = [{'command': 'model.edges', 'params': {'body': name}}
                for name in names]
    replies = run_measure(build['host'], commands, str(output), 'end-projection')
    if len(replies) != len(names):
        raise ValueError('Missing body edge replies for end projection')
    geometry = dict(zip(names, replies))
    return write_overlay(build['code'], build['measure'], geometry, pdf, output)
