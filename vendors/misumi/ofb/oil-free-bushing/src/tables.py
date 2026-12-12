"""Derive straight design lookup tables from cited catalog data."""
import csv
from pathlib import Path


def tables(design):
    if design != 'ofb-straight':
        raise ValueError(design)
    path = Path(__file__).resolve().parent.parent / 'data/straight-sizes.csv'
    with path.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    return {'sizes.csv': [['key', 'bore', 'outside', 'lengths', 'source', 'page']] + [
        [r['type'] + r['size'], r['bore_mm'], r['outer_mm'], r['lengths_mm'],
         r['source'], r['page']] for r in rows]}
