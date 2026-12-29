"""Publish reader tables solely from the independent catalog CSVs."""
import csv
from pathlib import Path

def tables(design):
    data = Path(__file__).resolve().parents[1] / 'data'
    result = {}
    for name in ('sizes.csv', 'types.csv'):
        with (data / name).open(newline='') as stream:
            result[name] = list(csv.reader(stream))
    return result
