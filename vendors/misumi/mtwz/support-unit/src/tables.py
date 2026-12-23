"""Reproduce the design tables from the cited catalog data."""
import csv
from .catalogue import DATA


def _rows(name):
    with (DATA / name).open(newline='') as stream:
        return list(csv.reader(stream))


def tables(design):
    if design == 'mtuz':
        return {'support.csv': _rows('support.csv')}
    return {name: _rows(name) for name in ('units.csv', 'support.csv', 'accessory.csv', 'plates.csv', 'approx.csv', 'body.csv')}
