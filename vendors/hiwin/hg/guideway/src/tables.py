"""Generate reader tables from independently parsed catalogue sample codes."""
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
    blocks = [['key', 'H', 'H1', 'W', 'B', 'C', 'L1', 'L', 'bore', 'depth']]
    from .catalogue import block_dims, SIZES
    for kind in 'HWL':
        for size in SIZES:
            for load in 'CH':
                for mount in 'ABC':
                    try:
                        b = block_dims(kind, size, load, mount)
                    except CodeError:
                        continue
                    blocks.append(['HG'+kind+size+load+mount] + [str(b[k]) for k in ('H','H1','W','B','C','L1','L')] +
                                  [str(b.get('hole_d', b['M'][1:])), str(b['M_depth'] or b['H']-b['H1'])])
    details = read_csv(Path(__file__).parents[1]/'data/block-details.csv')
    auxiliary = [['key', 'K1', 'K2', 'G', 'H2', 'H3']] + [[r[k] for k in ('key','K1','K2','G','H2','H3')] for r in details]
    return {'auxiliary.csv': auxiliary, 'blocks.csv': blocks, 'refusals.csv': refusals, 'rails.csv': rails}
