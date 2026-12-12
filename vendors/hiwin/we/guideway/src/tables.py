"""Design table projection; no SolidCraft or optional PDF dependencies."""
from .catalogue import read


def tables(design):
    if design == 'we-rail':
        lengths = read('lengths')
        rows = [['code', 'size', 'configuration', 'source', 'page']]
        for row in lengths:
            for length in dict.fromkeys(row['standard_lengths'].split('|') + [row['max_standard_length']]):
                for accuracy in ('C', 'H', 'P'):
                    rows.append(['WER' + row['size'] + 'R' + length + accuracy,
                                 row['size'], row['size'] + '_' + length, 'S1', '62,72'])
        return {'rail_codes.csv': rows}
    if design != 'we-guideway':
        raise ValueError(design)
    result = {}
    for name in ('square', 'flange', 'bottom', 'lengths', 'protection', 'seals'):
        rows = read(name)
        columns = list(rows[0])
        result[name + '.csv'] = [columns] + [[row[c] for c in columns] for row in rows]
    return result
