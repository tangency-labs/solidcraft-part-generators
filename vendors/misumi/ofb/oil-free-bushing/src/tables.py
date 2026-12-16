"""Derive design lookup tables from cited catalog data."""
import csv
from pathlib import Path


def tables(design):
    families = {
        'ofb-straight': ('straight-sizes.csv', ('MPBZ', 'MPBZU')),
        'ofb-bronze-straight': ('bronze-sizes.csv', ('SHBZ', 'SHBR')),
        'ofb-bronze-shoulder': ('bronze-sizes.csv', ('SHFZ', 'MPGZ')),
    }
    from .g6_flange import SIZES as g6_sizes
    if design in ('ofb-compact-2', 'ofb-compact-4'):
        path = Path(__file__).resolve().parent.parent / 'data/compact-flange-sizes.csv'
        with path.open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        with (path.parent / 'flange-sizes.csv').open(newline='') as stream:
            rows += [r for r in csv.DictReader(stream) if r['type'] == 'MPTNZ']
        rows += [r for r in g6_sizes.values() if r['type'] == 'MPTNP' and r['hole_count'] == design[-1]]
        return {'sizes.csv': [['key', 'bore', 'outside', 'lengths', 'source', 'page']] + [
            [r['type'] + r['size'], r['size'], r['outer_mm'], r['lengths_mm'],
             r['source'], r['page']] for r in rows if r['hole_count'] == design[-1]]}
    if design == 'ofb-square':
        path = Path(__file__).resolve().parent.parent / 'data/flange-sizes.csv'
        with path.open(newline='') as stream:
            rows = [r for r in csv.DictReader(stream) if r['type'] == 'MPTSZ']
        return {'sizes.csv': [['key', 'bore', 'outside', 'lengths', 'source', 'page']] + [
            [r['type'] + r['size'], r['size'], r['outer_mm'], r['lengths_mm'],
             r['source'], r['page']] for r in rows]}
    if design in ('ofb-round-2', 'ofb-round-4'):
        path = Path(__file__).resolve().parent.parent / 'data/flange-sizes.csv'
        with path.open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        with (path.parent / 'bronze-flange-sizes.csv').open(newline='') as stream:
            rows += list(csv.DictReader(stream))
        with (path.parent / 'thrust-flange-sizes.csv').open(newline='') as stream:
            rows += list(csv.DictReader(stream))
        rows = [r for r in rows if r['type'] in ('MPTZ', 'SHTZ', 'MPKZ') and r['hole_count'] == design[-1]]
        rows += [r for r in g6_sizes.values() if r['type'] == 'MPTP' and r['hole_count'] == design[-1]]
        return {'sizes.csv': [['key', 'bore', 'outside', 'lengths', 'source', 'page']] + [
            [r['type'] + r['size'], r['size'], r['outer_mm'], r['lengths_mm'],
             r['source'], r['page']] for r in rows]}
    if design not in families:
        raise ValueError(design)
    filename, types = families[design]
    path = Path(__file__).resolve().parent.parent / 'data' / filename
    with path.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    if design == 'ofb-bronze-shoulder':
        with (path.parent / 'copper-shoulder-sizes.csv').open(newline='') as stream:
            rows += list(csv.DictReader(stream))
    result = [['key', 'bore', 'outside', 'lengths', 'source', 'page']]
    selected = [r for r in rows if r['type'] in types]
    result += [[r['type'] + r['size'], r['bore_mm'], r['outer_mm'], r['lengths_mm'],
                r['source'], r['page']] for r in selected]
    if design == 'ofb-bronze-straight':
        from .end_details import details
        labels = {r['dimension']: r for r in details('SHBZ')}
        values = [format((float(labels[k]['lower']) + float(labels[k]['upper']))/2, 'g')
                  for k in ('bore end rounds (2)', 'outside end chamfer',
                            'inlet guide axial length')]
        result[0] += ['end_r', 'end_c', 'guide_l', 'note']
        for output in result[1:]:
            output += values + ['S449 section view: midpoint printed end ranges; right outside guide 15 deg']
    if design == 'ofb-straight':
        from .end_details import details
        guide = next(r for r in details('MPBZU') if r['dimension'] ==
                     'inlet guide diameter deviation from nominal D')
        deviation = (float(guide['lower']) + float(guide['upper']))/2
        result[0].append('guide_d')
        for output, row in zip(result[1:], selected):
            diameter = float(row['outer_mm']) + (deviation if row['type'] == 'MPBZU'
                else (float(row['outer_lower_mm']) + float(row['outer_upper_mm']))/2)
            output.append(f'{diameter:.4f}')
    if design in ('ofb-straight', 'ofb-bronze-shoulder'):
        with (path.parent / 'end-profile-values.csv').open(newline='') as stream:
            choices = {r['key']: r for r in csv.DictReader(stream)}
        fields = ['end_inner_r', 'end_outer_r', 'end_detail_r', 'note']
        result[0] += fields
        for output in result[1:]:
            output += [choices[output[0]][k] for k in fields]
    return {'sizes.csv': result}
