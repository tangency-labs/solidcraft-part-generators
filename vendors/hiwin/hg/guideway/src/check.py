"""Independent body-bound and cylindrical mounting-interface measurements."""
from runtime.check import Rows, run_measure, hole_cylinders, uniq
from .catalogue import parse, DATA
from runtime.table import read_csv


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
            # End envelopes are separate appearance bodies. Measure their union
            # with the steel body, rather than substituting the requested L.
            ends = []
            if block:
                prefix = block['name'].rsplit('Block', 1)[0] + 'block' + str(i) + '_End'
                ends = [b['bbox'] for n, b in bodies.items()
                        if n.startswith(prefix) and '(appearance, approximate)' in n]
            overall = ([box] if box else []) + ends
            length = (max(b['max'][0] for b in overall)-min(b['min'][0] for b in overall)
                      if box and len(ends) == 2 else None)
            rows.num('block '+str(i+1)+' L', part.block['L'], length, .005,
                     'S7 p.38-42', 'Overall end envelopes; end shape is appearance, approximate')
            mounting(rows, faces.get(block['name'],[]) if block else [], part, part.block, box)
    catalogue_gaps(rows, part)
    rows.gap('catalogue outline', 0, None, 'S7 p.38-43', 'Vector measurement and per-size overlays pending; flange steps and raceways not modelled.')
    return rows


def catalogue_gaps(rows, part):
    """Keep each unmeasured printed datum visible, including its expected value.

    These are GAP rows, never substitutions of design parameters for measurements.
    """
    if part.kind != 'rail':
        key = part.series + part.size + part.load + part.mount
        detail = next(r for r in read_csv(DATA/'block-details.csv') if r['key'] == key)
        source = detail['source'] + ' ' + detail['page']
        for label in ('K1', 'K2', 'G', 'T', 'T1', 'T2', 'H2', 'H3'):
            if detail[label]:
                rows.gap('block '+label, float(detail[label]), None, source,
                         'Printed datum; stepped body/accessory interface is not yet measured independently.')
        rows.gap('block mass kg', float(detail['mass_kg']), None, source,
                 'No density for the complete mixed-component block is established by the supplied catalogue pages. No density inferred from model volume.')
        if part.block['hole'] == 'thread':
            rows.gap('block nominal M depth', part.block['M_depth'], None, source,
                     'Recipe requests nominal cylindrical holes; blind depth measurement is not implemented.')
    if part.kind != 'block':
        key = 'HGR' + part.size + part.rail_mount
        detail = next(r for r in read_csv(DATA/'rail-masses.csv') if r['key'] == key)
        source = detail['source'] + ' ' + detail['page']
        rows.gap('rail mass kg/m', float(detail['mass_kg_m']), None, source,
                 'No independently stated material density in the supplied pages; no mass comparison or density fitting.')
        label = 'h' if part.rail_mount == 'R' else 'hT'
        rows.gap('rail '+label, part.rail[label], None, source,
                 'Printed hole depth; independent cylindrical extent measurement is not implemented.')
