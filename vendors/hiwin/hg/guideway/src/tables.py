"""Generate reader tables from independently parsed catalog sample codes."""
from pathlib import Path
from .catalogue import parse, RAIL, SET, BLOCK, CodeError

def tables(design):
    if design != 'hg-guideway':
        raise ValueError(design)
    refusals = [['key', 'reason']]
    for line in (Path(__file__).parents[1]/'codes.txt').read_text().splitlines():
        code = line.split('#')[0].strip()
        if code.startswith('!'):
            try:
                parse(code[1:])
            except CodeError as ex:
                refusals.append([code[1:], str(ex)])
            else:
                raise ValueError('Refused code accepted: '+code)
    from runtime.table import read_csv
    rail_rows = read_csv(Path(__file__).parents[1]/'data/rails.csv')
    headers = ['key', 'WR', 'HR', 'D', 'h', 'd', 'P', 'Es', 'tap', 'hT']
    rails = [headers]
    for row in rail_rows:
        rails.append([row['size']] + [row[k] for k in headers[1:7]] +
                     [row['Es'], row['S'][1:], row['hT']])
    blocks = [['key', 'H', 'H1', 'W', 'B', 'C', 'L1', 'L', 'bore', 'depth', 'step', 'flange', 'body', 'endw', 'relief']]
    from .catalogue import block_dims, profile, SIZES
    for kind in 'HWL':
        for size in SIZES:
            for load in 'CH':
                for mount in 'ABC':
                    try:
                        b = block_dims(kind, size, load, mount)
                    except CodeError:
                        continue
                    look = profile(kind, b)
                    blocks.append(['HG'+kind+size+load+mount] + [str(b[k]) for k in ('H','H1','W','B','C','L1','L')] +
                                  [str(b.get('hole_d', b['M'][1:])), str(b['M_depth']), str(look['side_step'])] +
                                  [str(b.get('T1', 'NONE'))] +
                                  [str(look.get(k, 'NONE')) for k in ('body_width', 'end_width', 'relief_d')])
    details = read_csv(Path(__file__).parents[1]/'data/block-details.csv')
    auxiliary = [['key', 'K1', 'K2', 'G', 'H2', 'H3', 'T']] + [[r[k] for k in ('key','K1','K2','G','H2','H3','T')] for r in details]
    lengths = [['key', 'SS', 'ZZ', 'DD', 'KK', 'E2_SS', 'E2_ZZ', 'E2_DD', 'E2_KK']]
    lengths += [[r[k] for k in lengths[0]] for r in read_csv(Path(__file__).parents[1]/'data/protection-lengths.csv')]
    return {'lengths.csv': lengths, 'auxiliary.csv': auxiliary, 'blocks.csv': blocks, 'refusals.csv': refusals, 'rails.csv': rails}
