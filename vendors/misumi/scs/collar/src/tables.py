"""Reproduce design tables from independently cited catalog data."""
from .catalog import PARENTHESIZED, _rows


def widths(name, column='B'):
    """The printed widths (Ds on p.347) of each D, so a refusal can list them."""
    listed = {}
    for row in _rows(name):
        listed.setdefault(row['D'], []).append(row[column])
    return [['key', 'widths']] + [[bore, ', '.join(values)] for bore, values in listed.items()]


def tables(design):
    if design == 'scs-shoulder':
        from .catalog import shoulder_samples, shoulder_selection
        grouped = {}
        for code in shoulder_samples():
            row = shoulder_selection(code)
            length = 'long' if row['type'].endswith('LS') else 'short'
            key = row['D'] + '-' + row['Ds'] + '-' + length
            grouped.setdefault(key, []).append(row['type'])
        return {'widths.csv': widths('shoulder', 'Ds'), 'sizes.csv': [['key', 'types']] + [
            [key, '|'.join(types)] for key, types in sorted(grouped.items())]}
    if design == 'scs-through':
        return {'widths.csv': widths('through-holes'), 'sizes.csv': [['key', 'types']] + [
            [r['D'] + '-' + r['B'], '|'.join(
                t for t in r['types'].split('|') if t.endswith('M'))]
            for r in _rows('through-holes') if r['ordering_conflict'] == 'false']}
    if design == 'scs-three':
        return {'widths.csv': widths('counterbored'), 'sizes.csv': [['key', 'types']] + [
            [r['D'] + '-' + r['B'], '|'.join(
                t for t in r['types'].split('|') if t.endswith('GT'))]
            for r in _rows('counterbored') if any(
                t.endswith('GT') for t in r['types'].split('|'))]}
    if design == 'scs-counterbored':
        return {'widths.csv': widths('counterbored'), 'sizes.csv': [['key', 'types']] + [
            [r['D'] + '-' + r['B'], '|'.join(
                t for t in r['types'].split('|') if not t.endswith('GT'))]
            for r in _rows('counterbored')]}
    if design == 'scs-split':
        return {'widths.csv': widths('split-standard'), 'sizes.csv': [['key', 'types']] + [
            [r['D'] + '-' + r['B'], r['types']]
            for r in _rows('split-standard')]}
    if design != 'scs-slit':
        raise ValueError(design)
    rows = [r for r in _rows('slit-standard') if r['types']
            and not any('/' in r[k] for k in ('D1', 'M', 'd', 'R', 'X', 'Y'))]
    excluded = [['key', 'reason']] + [
        [r['code'], PARENTHESIZED] for r in _rows('slit-not-modeled')]
    return {'excluded.csv': excluded, 'widths.csv': widths('slit-standard'), 'sizes.csv': [['key', 'types']] + [
        [r['D'] + '-' + r['B'], r['types']] for r in rows]}
