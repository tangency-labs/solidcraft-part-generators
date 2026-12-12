"""Deterministic design tables from cited catalogue rows."""
import csv
from pathlib import Path

def tables(design):
    if design != 'qe-guideway':
        raise ValueError(design)
    with (Path(__file__).resolve().parents[1]/'data/blocks.csv').open(newline='') as f:
        return {'blocks.csv': list(csv.reader(f))}
