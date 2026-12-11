"""Generate reader tables from independently parsed catalogue sample codes."""
from pathlib import Path
from .catalogue import parse

def tables(design):
    if design != 'hg-guideway':
        raise ValueError(design)
    codes = [['key', 'configuration']]
    refusals = [['key', 'reason']]
    for line in (Path(__file__).parents[1]/'codes.txt').read_text().splitlines():
        body = line.split('#')[0].strip()
        if not body:
            continue
        if body.startswith('!'):
            try:
                parse(body[1:])
            except ValueError as ex:
                refusals.append([body[1:], str(ex)])
            else:
                raise ValueError('Refused code accepted: '+body)
        else:
            parse(body)
            codes.append([body, body])
    return {'codes.csv': codes, 'refusals.csv': refusals}
