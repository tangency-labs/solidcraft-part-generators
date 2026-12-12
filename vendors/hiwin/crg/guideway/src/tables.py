"""Reproduce design tables from cited catalogue data."""
import csv
from .guideway import DATA
def tables(design):
    with (DATA / 'blocks.csv').open(newline='') as stream:
        return {'blocks.csv': list(csv.reader(stream))}
