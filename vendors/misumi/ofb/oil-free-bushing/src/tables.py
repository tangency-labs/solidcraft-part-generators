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
    return {'sizes.csv': [['key', 'bore', 'outside', 'lengths', 'source', 'page']] + [
        [r['type'] + r['size'], r['bore_mm'], r['outer_mm'], r['lengths_mm'],
         r['source'], r['page']] for r in rows if r['type'] in types]}
