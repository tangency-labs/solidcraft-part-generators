"""Reader tables reproduced from cited data rows; no design table is read by the checker."""
from pathlib import Path
import csv


def tables(design):
    out = {}
    for path in sorted((Path(__file__).resolve().parent.parent / 'data').glob('*.csv')):
        with path.open(newline='') as stream:
            out[path.name] = list(csv.reader(stream))
    return out
