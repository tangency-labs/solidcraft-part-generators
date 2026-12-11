"""Independent checks of catalogue envelopes; unresolved features remain GAPs."""
from runtime.check import Rows, run_measure, hole_cylinders
from .catalogue import _EGH, _EGW
from runtime.table import num


# Read catalogue data independently of the design configuration tables.
from pathlib import Path
from runtime.table import read_csv
_MASSES = read_csv(Path(__file__).parent.parent / 'data/masses.csv')
RAIL_MASS = {r['size']: num(r['rail_kg_m']) for r in _MASSES}
BLOCK_MASS = {series: {r['size']: (num(r['short_kg']), num(r['long_kg']))
                      for r in _MASSES if r['series'] == series}
              for series in ('EGH', 'EGW')}


def check(part, design, out):
    commands = [{'command': 'inspect.measure', 'params': {}}]
    if part.kind != 'block':
        commands.append({'command': 'model.faces', 'params': {'body': 'Rail'}})
    result = run_measure(design, commands, out, 'eg-envelope')
    bodies = {b['name']: b for b in result[0]['bodies']}
    rows = Rows()
    if part.kind != 'block':
        bounds = bodies.get('Rail', {}).get('bbox', {})
        lo, hi = bounds.get('min', [None]*3), bounds.get('max', [None]*3)
        for axis, label, expected in [(0, 'Rail length', part.rail_length), (1, 'WR', part.rail['WR']), (2, 'HR', part.rail['HR'])]:
            actual = None if lo[axis] is None else hi[axis]-lo[axis]
            rows.num(label, expected, actual, .005, 'S15 p.56-59')
    if part.block:
        for i in range(part.n_blocks):
            bounds = bodies.get(f'Block {i+1}', {}).get('bbox', {})
            lo, hi = bounds.get('min', [None]*3), bounds.get('max', [None]*3)
            for label, expected, actual in [('H', part.block['H'], hi[2]), ('H1', part.block['H1'], lo[2]), ('W', part.block['W'], None if lo[1] is None else hi[1]-lo[1]), ('L1', part.block['L1'], None if lo[0] is None else hi[0]-lo[0])]:
                rows.num(f'Block {i+1} {label}', expected, actual, .005, 'S15 p.57-59')
    # Keep every unmeasured printed label visible individually. Missing geometry
    # is a failure, never a successful gap or a value echoed from design tables.
    if part.kind != 'block':
        reply = result[1] if len(result) > 1 else {}
        if isinstance(reply, list):
            reply = reply[0] if reply else {}
        holes = [h for h in hole_cylinders(reply.get('faces', [])) if abs(h['axis'][2]) > .999]
        # Group by measured diameter, then check every axis location rather
        # than taking a mean that could hide an incorrect pitch or radius.
        for label in ('D', 'd'):
            expected = part.rail[label]
            group = sorted((h for h in holes if abs(2*h['radius']-expected) < .005),
                           key=lambda h: h['origin'][0])
            rows.eq('Rail '+label+' count', part.holes, len(group), 'S15 p.56-59')
            for i in range(part.holes):
                h = group[i] if i < len(group) else None
                rows.num(f'Rail {label} {i+1} diameter', expected,
                         2*h['radius'] if h else None, .005, 'S15 p.57-59')
                rows.num(f'Rail {label} {i+1} centre Y', 0,
                         h['origin'][1] if h else None, .005, 'S15 p.57-59')
                rows.num(f'Rail {label} {i+1} position E+iP',
                         part.end_distance+i*part.rail['P'],
                         h['origin'][0] if h else None, .005, 'S15 p.56 Eq.2.2')
        rows.num('Rail h', part.rail['h'], None, .005, 'S15 p.57-59',
                 'Counterbore floor measurement not implemented')
        rows.gap('Rail mass kg/m', RAIL_MASS[part.size], None, 'S15 p.57-59 Weight',
                 'No density is published in the supplied pages; no mass comparison claimed')
    if part.block:
        raw = (_EGH if part.series == 'EGH' else _EGW)[part.size]
        for label in ('N', 'B', 'B1', 'C', 'L', 'K1', 'K2', 'G', 'T', 'T1', 'H2', 'H3'):
            if label == 'T1' and part.series == 'EGH':
                continue
            if label == 'C' and part.load == 'S':
                continue  # A dash is not a printed dimension.
            key = {'C': 'C_ca', 'L': 'L_sa' if part.load == 'S' else 'L_ca',
                   'K1': 'K1_sa' if part.load == 'S' else 'K1_ca'}.get(label, label)
            rows.num('Block '+label, num(raw[key]), None, .005, 'S15 '+raw['page'],
                     'Independent feature measurement not implemented')
        nominal = num(raw['hole_d_b']) if part.mount == 'B' else float(raw['M'][1:])
        rows.num('Block nominal mounting diameter', nominal, None, .005, 'S15 '+raw['page'])
        if part.series == 'EGH':
            rows.num('Block mounting depth l', num(raw['l']), None, .005, 'S15 '+raw['page'])
        rows.gap('Block mass kg', BLOCK_MASS[part.series][part.size][part.load == 'C'],
                 None, 'S15 '+raw['page']+' Weight',
                 'No density is published in the supplied pages; caps and raceways are simplified')
    return rows
