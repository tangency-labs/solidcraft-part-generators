"""Generate reader tables from independently parsed catalogue sample codes."""
from pathlib import Path
from .catalogue import parse, RAIL, SET, BLOCK, CodeError

def tables(design):
    if design != 'hg-guideway':
        raise ValueError(design)
    codes = [['key', 'configuration']]
    aliases = {}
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
            # Precision, preload and material do not alter this nominal geometry.
            # Keep length, count, mounting and size in the key: never substitute
            # an envelope with different fit dimensions for an unsupported code.
            part = parse(body)
            match = (RAIL if part.kind == 'rail' else SET if part.kind == 'set' else BLOCK).match(body)
            # Optional groups have start=-1 when absent; derive the stem from
            # the last mandatory group instead.
            last = 'length' if part.kind != 'block' else 'mount'
            stem = body[:match.end(last)]
            preloads = ('',) if part.kind == 'rail' else ('', 'Z0', 'ZA', 'ZB') if part.kind == 'set' else ('', 'Z0', 'ZA')
            precisions = ('', 'C', 'H', 'P', 'SP', 'UP') if part.kind == 'set' else ('', 'C', 'H', 'P')
            for preload in preloads:
                for precision in precisions:
                    for material in ('', 'M'):
                        alias = stem + preload + precision + material
                        try:
                            parse(alias)
                        except CodeError:
                            continue
                        aliases.setdefault(alias, body)
    explicit = {row[0] for row in codes[1:]}
    codes.extend([alias, config] for alias, config in sorted(aliases.items()) if alias not in explicit)
    from runtime.table import read_csv
    rail_rows = read_csv(Path(__file__).parents[1]/'data/rails.csv')
    headers = ['key', 'WR', 'HR', 'D', 'h', 'd', 'P', 'Es', 'tap', 'hT']
    rails = [headers]
    for row in rail_rows:
        rails.append([row['size']] + [row[k] for k in headers[1:7]] +
                     [row['Es'], row['S'][1:], row['hT']])
    return {'codes.csv': codes, 'refusals.csv': refusals, 'rails.csv': rails}
