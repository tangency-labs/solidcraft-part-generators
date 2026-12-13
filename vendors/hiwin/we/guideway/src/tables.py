"""Design table projection; no SolidCraft or optional PDF dependencies."""
from .catalogue import read, rail_layout, rail_holes_fit


def tables(design):
    if design in ('we-rail', 'we-bottom-rail'):
        mounting = 'R' if design == 'we-rail' else 'T'
        lengths = read('lengths')
        rows = [['code', 'size', 'configuration', 'source', 'page', 'end_distance']]
        for row in lengths:
            for value in range(100, int(row['max_length']) + 1):
                count, end = rail_layout(int(row['size']), value)
                if not rail_holes_fit(int(row['size']), end, mounting):
                    continue
                template_length = (count - 1) * int(row['P']) + 2 * int(row['E'])
                if template_length < 100:
                    template_length = 100
                length = str(value)
                for accuracy in ('C', 'H', 'P'):
                    rows.append(['WER' + row['size'] + mounting + length + accuracy,
                                 row['size'], row['size'] + '_' + str(template_length), 'S1',
                                 '62,72' if mounting == 'R' else '62,72,75', str(end)])
        return {('rail_codes.csv' if mounting == 'R' else 'bottom_rail_codes.csv'): rows}
    if design != 'we-guideway':
        raise ValueError(design)
    result = {}
    for name in ('square', 'flange', 'bottom', 'lengths', 'protection', 'seals'):
        rows = read(name)
        columns = list(rows[0])
        result[name + '.csv'] = [columns] + [[row[c] for c in columns] for row in rows]
    return result
