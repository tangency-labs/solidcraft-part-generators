"""Design lookup tables derived from catalogue data and registered examples."""
from pathlib import Path
from .catalogue import parse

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
    return {'codes.csv': good, 'refusals.csv': bad}
