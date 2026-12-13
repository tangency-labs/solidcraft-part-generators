"""Reproduce the design tables from the cited catalog data."""
import csv
from .guideway import DATA, BLOCKS


def _rows(name):
    with (DATA / name).open(newline='') as stream:
        return list(csv.reader(stream))


def sizes():
    """End-cap envelope per size: the square block width and the flange
    block height (pp.183 and 185), used only for appearance."""
    rows = [['size', 'cap_w', 'cap_top']]
    for size in ('15', '20', '25', '30', '35', '45', '55', '65'):
        square = BLOCKS[f'CRGH{size}CA']
        flange = BLOCKS[f'CRGW{size}CC']
        rows.append([size, square['W'], flange['H']])
    return rows


def lengths():
    """Nominal overall block length per protection option (p.179)."""
    rows = [['key', 'L']]
    for row in _rows('protection-lengths.csv')[1:]:
        model, option, length = row[:3]
        rows.append([f'{model[3:]}_{option}', length])
    return rows


def tables(design):
    return {'blocks.csv': _rows('blocks.csv'), 'rails.csv': _rows('rails.csv'),
            'sizes.csv': sizes(), 'lengths.csv': lengths()}
