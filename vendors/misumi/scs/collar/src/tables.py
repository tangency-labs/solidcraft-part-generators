"""Reproduce draft design tables from independently cited catalog data."""
from .catalog import _rows


def tables(design):
    if design == 'scs-shoulder':
        from .catalog import shoulder_samples, shoulder_selection
        grouped = {}
        for code in shoulder_samples():
            row = shoulder_selection(code)
            length = 'long' if row['type'].endswith('LS') else 'short'
            key = row['D'] + '-' + row['Ds'] + '-' + length
            grouped.setdefault(key, []).append(row['type'])
        return {'sizes.csv': [['key', 'types']] + [
            [key, '|'.join(types)] for key, types in sorted(grouped.items())]}
    if design == 'scs-through':
        return {'sizes.csv': [['key', 'types']] + [
            [r['D'] + '-' + r['B'], '|'.join(
                t for t in r['types'].split('|') if t.endswith('M'))]
            for r in _rows('through-holes') if r['ordering_conflict'] == 'false']}
    if design == 'scs-three':
        return {'sizes.csv': [['key', 'types']] + [
            [r['D'] + '-' + r['B'], '|'.join(
                t for t in r['types'].split('|') if t.endswith('GT'))]
            for r in _rows('counterbored') if any(
                t.endswith('GT') for t in r['types'].split('|'))]}
    if design == 'scs-counterbored':
        return {'sizes.csv': [['key', 'types']] + [
            [r['D'] + '-' + r['B'], '|'.join(
                t for t in r['types'].split('|') if not t.endswith('GT'))]
            for r in _rows('counterbored')]}
    if design == 'scs-split':
        return {'sizes.csv': [['key', 'types']] + [
            [r['D'] + '-' + r['B'], r['types']]
            for r in _rows('split-standard')]}
    if design != 'scs-slit':
        raise ValueError(design)
    rows = [r for r in _rows('slit-standard') if r['types']
            and not any('/' in r[k] for k in ('D1', 'M', 'd', 'R', 'X', 'Y'))]
    from .migration import MIGRATION
    migration = [['key', 'standard_code']] + [
        [code, row['standard_code'] or 'NONE']
        for code, row in sorted(MIGRATION.items())]
    excluded = [['key', 'reason']] + [
        [r['code'], r['reason']] for r in _rows('slit-not-modeled')]
    return {'migration.csv': migration, 'excluded.csv': excluded, 'sizes.csv': [['key', 'types']] + [
        [r['D'] + '-' + r['B'], r['types']] for r in rows]}
