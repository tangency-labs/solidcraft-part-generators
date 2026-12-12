"""Deterministic design tables from cited catalogue rows."""
import csv
from pathlib import Path

def tables(design):
    if design != 'qe-guideway':
        raise ValueError(design)
    result = {}
    for name in ('blocks.csv', 'protection.csv'):
        with (Path(__file__).resolve().parents[1]/'data'/name).open(newline='') as f:
            result[name] = list(csv.reader(f))
    return result
