"""Independent body-bound and cylindrical mounting-interface measurements."""
from runtime.check import Rows, run_measure, hole_cylinders, uniq
from .catalogue import parse


def mounting(rows, faces, part, block=None, box=None):
    """Measure axes from model faces; never use design parameters as actuals."""
    holes = [h for h in hole_cylinders(faces) if abs(h['axis'][2]) > .999]
    source = 'S7 p.38-43'
    if block is not None:
        d = block['hole_d'] if block['hole'] == 'through' else float(block['M'][1:])
        rows.eq('block mounting hole count', 4, len(holes), source)
        for i, hole in enumerate(holes):
            rows.num(f'block mounting diameter {i+1}', d, 2*hole['radius'], .005, source, 'Nominal hole; thread helix not modelled')
        xs = uniq([h['origin'][0] for h in holes])
        ys = uniq([h['origin'][1] for h in holes])
        rows.num('block C', block['C'], xs[-1]-xs[0] if len(xs)==2 else None, .005, source)
        rows.num('block B', block['B'], ys[-1]-ys[0] if len(ys)==2 else None, .005, source)
        rows.num('block B1', block['B1'], ys[0]-box['min'][1] if len(ys)==2 and box else None, .005, source)
        rows.num('assembly N', block['N'], None if box is None else (-part.rail['WR']/2-box['min'][1]), .005, source)
    else:
        r = part.rail
        diameters = [('d', r['d']), ('D', r['D'])] if part.rail_mount == 'R' else [('S nominal diameter', float(r['S'][1:]))]
        for label, diameter in diameters:
            group = [h for h in holes if abs(2*h['radius']-diameter)<.005]
            rows.eq('rail '+label+' hole count', part.holes, len(group), source)
            for i, h in enumerate(group):
                rows.num(f'rail {label} diameter {i+1}', diameter, 2*h['radius'], .005, source)
                rows.num(f'rail {label} centreline {i+1}', 0, h['origin'][1], .005, source)
            xs = uniq([h['origin'][0] for h in group])
            rows.num('rail '+label+' E left', part.end_distance, xs[0] if xs else None, .005, 'S7 p.37')
            rows.num('rail '+label+' E right', part.end_distance, part.rail_length-xs[-1] if xs else None, .005, 'S7 p.37')
            for i in range(1,len(xs)):
                rows.num(f'rail {label} P {i}', r['P'], xs[i]-xs[i-1], .005, 'S7 p.37')


def check(part, design, out):
    result = run_measure(design, [{'command': 'inspect.measure', 'params': {}}], out, 'hg-envelope')
    bodies = {b['name']: b for b in result[0]['bodies']}
    rows = Rows()
    selected = [(n,b) for n,b in bodies.items() if n.endswith('_Rail') or any(n.endswith('_Block'+str(i+1)) for i in range(part.n_blocks))]
    face_results = run_measure(design, [{'command':'model.faces','params':{'body':n}} for n,b in selected], out, 'hg-mounting') if selected else []
    faces = {n: (v['faces'] if isinstance(v,dict) else v[0]['faces']) for (n,b),v in zip(selected,face_results)}
    rail = next((b for n, b in bodies.items() if n.endswith('_Rail')), None)
    if part.kind != 'block':
        for axis, key, expected in [(0, 'length', part.rail_length), (1, 'WR', part.rail['WR']), (2, 'HR', part.rail['HR'])]:
            box = rail['bbox'] if rail else None
            actual = box['max'][axis]-box['min'][axis] if box else None
            rows.num('rail '+key, expected, actual, .005, 'S7 p.37-43')
        mounting(rows, faces.get(rail['name'],[]) if rail else [], part)
    if part.kind != 'rail':
        for i in range(part.n_blocks):
            block = next((b for n, b in bodies.items() if n.endswith('_Block'+str(i+1))), None)
            box = block['bbox'] if block else None
            for key, expected, actual in [
                ('L1', part.block['L1'], box['max'][0]-box['min'][0] if box else None),
                ('W', part.block['W'], box['max'][1]-box['min'][1] if box else None),
                ('H', part.block['H'], box['max'][2] if box else None),
                ('H1', part.block['H1'], box['min'][2] if box else None)]:
                rows.num('block '+str(i+1)+' '+key, expected, actual, .005, 'S7 p.38-42')
            mounting(rows, faces.get(block['name'],[]) if block else [], part, part.block, box)
    rows.gap('remaining labelled dimensions', 0, None, 'S7 p.38-43', 'Depths, flange steps and accessory datums still need independent measurements and complete geometry.')
    rows.gap('catalogue outline', 0, None, 'S7 p.38-43', 'Vector measurement and per-size overlays pending; flange steps and raceways not modelled.')
    rows.gap('published mass', 0, None, 'S7 p.38-43', 'Block kg and rail kg/m are printed; independent material density and complete geometry are unavailable. No mass comparison claimed.')
    return rows
