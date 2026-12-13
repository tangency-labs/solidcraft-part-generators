"""Derive design lookup tables from cited catalog data."""
import csv
from pathlib import Path


def tables(design):
    families = {
        'ofb-straight': ('straight-sizes.csv', ('MPBZ', 'MPBZU')),
        'ofb-bronze-straight': ('bronze-sizes.csv', ('SHBZ', 'SHBR')),
        'ofb-bronze-shoulder': ('bronze-sizes.csv', ('SHFZ',)),
    }
    if design not in families:
        raise ValueError(design)
    filename, types = families[design]
    path = Path(__file__).resolve().parent.parent / 'data' / filename
    with path.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    return {'sizes.csv': [['key', 'bore', 'outside', 'lengths', 'source', 'page']] + [
        [r['type'] + r['size'], r['bore_mm'], r['outer_mm'], r['lengths_mm'],
         r['source'], r['page']] for r in rows if r['type'] in types]}
