"""Shared helpers of the stopper and HNTASN8 readers: the CSV reader and the HFS slot values (read, never copied)."""
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
SERIES = DATA.parents[2] / 'hfs/extrusion/data/series-common.csv'
REFUSAL = 'not sold on MISUMI US (2019 US catalogue)'
FILLS = ('mouth', 'lip', 'cavity', 'depth', 'core')


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def series_values(profile):
    """The slot values of an HFS profile, from the HFS extrusion's own table (ruling E: one authoritative copy)."""
    return {r['fills']: float(r['value']) for r in read(SERIES)
            if profile in r['applies'].split('|') and r['fills'] in FILLS}
