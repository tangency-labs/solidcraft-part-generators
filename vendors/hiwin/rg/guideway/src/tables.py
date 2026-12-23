"""Design lookup tables derived from catalogue data and registered examples."""
from pathlib import Path
from .catalogue import parse, SIZES
from itertools import permutations, product

def block_configurations():
    """All printed RGH/RGW block sizes and Table 2-9-22 dust lengths."""
    for series, mount in (('RGH', 'A'), ('RGW', 'C')):
        for size in SIZES:
            for load in ('C', 'H'):
                if size == '15' and load == 'H':
                    continue
                for dust in ('', '+ZZ', '+DD', '+KK'):
                    yield f'{series}{size}{load}{mount}{dust}'


def block_suffixes():
    """Finite interchangeable block suffix grammar, S17 pp.152-153.

    Precision/preload and E/E2 carry metadata; only dust changes the envelope.
    NONE represents the empty suffix in a numeric-safe text table.
    """
    accessories = {'': ''}
    for dust in ('', 'ZZ', 'DD', 'KK'):
        tokens = [t for t in (dust, 'E2') if t]
        groups = [(dust,)] if dust else []
        groups += [('E2',)]
        if dust:
            groups += list(permutations(tokens))
        for group in groups:
            for separators in product(('/', '+'), repeat=len(group)-1):
                tail = group[0]
                for sep, token in zip(separators, group[1:]):
                    tail += sep+token
                accessories['+'+tail] = dust if dust in group else ''
    for preload, precision in product(('', 'Z0', 'ZA'), ('', 'H', 'P')):
        for accessory, dust in sorted(accessories.items()):
            suffix = preload+precision+accessory
            yield [suffix or 'NONE', dust or 'NONE']


def tables(design):
    good = [['key', 'configuration']]
    bad = [['key', 'reason']]
    for line in (Path(__file__).resolve().parents[1]/'codes.txt').read_text().splitlines():
        if not line or line.startswith('#'): continue
        code = line.split()[0]
        if code.startswith('!'):
            try: parse(code[1:])
            except ValueError as ex: bad.append([code[1:], str(ex)])
        else:
            p = parse(code)
            if design == f'rg-{p.kind}-{p.n_blocks}': good.append([code, code])
    out = {'codes.csv': good, 'refusals.csv': bad}
    if design == 'rg-rail-0':
        from .catalogue import RAILS
        out['rails.csv'] = [['key', *next(iter(RAILS.values())).keys()]] + [
            [size, *row.values()] for size, row in RAILS.items()]
    if design == 'rg-block-1':
        existing = {r[0] for r in good}
        good.extend([code, code] for code in block_configurations() if code not in existing)
        out['block_suffixes.csv'] = [['key', 'dust']] + list(block_suffixes())
    from .catalogue import RAILS
    out['rails.csv'] = [['key', *next(iter(RAILS.values())).keys()]] + [
        [size, *row.values()] for size, row in RAILS.items()]
    dims = [['key', 'block_width', 'block_height', 'block_bottom', 'block_length',
             'body_length', 'hole_b', 'hole_c', 'hole_axis', 'thread_d', 'thread_depth', 'center_depth', 'center_roof', 'aux_k1', 'aux_k2', 'aux_g', 'aux_h2', 'aux_h3', 'side_t', 'flange_in',
             'underside_pad', 'pocket_d', 'pocket_roof', 'cap_width', 'cap_top']]
    from runtime.table import read_csv
    from .catalogue import CENTER_DEPTH, DATA, UNDERSIDE, cap_dims
    details = read_csv(DATA/'supplement.csv')
    for code in block_configurations():
        part = parse(code)
        detail = next(r for r in details if r['series'] == part.series and r['size'] == part.size and r['load'] == part.load)
        b = part.block
        # RGW, p.168: a 45 degree slope of run flange_in rises from the
        # underside H1, and an open pocket of width pocket_d below each outer
        # bore has its roof at H-T1. RGH has neither: its slope cut stays
        # underside_pad = 1 mm outside the block and its pocket cut ends 1 mm
        # below it, so both cuts remove nothing.
        flange = part.series == 'RGW'
        dims.append([code[2:], b['W'], b['H'], b['H1'], b['L'], b['L1'],
                     b['B'], b['C'], b['C1'] or b['C'], b['M'][1:], b['M_depth'],
                     CENTER_DEPTH[part.size] if flange else b['M_depth'],
                     round(b['H']-CENTER_DEPTH[part.size] if flange else b['H1']-1, 6),
                     *[detail[k] for k in ('K1', 'K2', 'G', 'H2', 'H3')], detail['T'],
                     b['W']*UNDERSIDE['slope_run_per_width'][0] if flange else 0,
                     0 if flange else 1,
                     round(float(b['M'][1:])*UNDERSIDE['pocket_width_per_thread'][0], 6),
                     round(b['H']-b['M_depth'] if flange else b['H1']-1, 6),
                     *cap_dims(part.size)])
    out['dimensions.csv'] = dims
    return out
