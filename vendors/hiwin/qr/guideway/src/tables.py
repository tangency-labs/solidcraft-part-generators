"""Reproduce the design tables from the cited catalog data."""
import csv
from .guideway import DATA, BLOCKS, END_CAP, SIZES


def _rows(name):
    with (DATA / name).open(newline='') as stream:
        return list(csv.reader(stream))


def sizes():
    """Per size: the end cap width and top, from the square block width and the flange block height."""
    return [['size', 'cap_w', 'cap_top']] + [[s, str(round(float(BLOCKS[f'QRH{s}CA']['W'])*END_CAP['width_per_square_width'], 6)),
                                             str(round(float(BLOCKS[f'QRW{s}CC']['H'])*END_CAP['top_per_flange_height'], 6))] for s in SIZES]


def tables(design):
    return {'blocks.csv': _rows('blocks.csv'), 'rails.csv': _rows('rails.csv'), 'lengths.csv': _rows('lengths.csv'),
            'sizes.csv': sizes(), 'shapes.csv': _rows('shape.csv'), 'center.csv': _rows('center-holes.csv')}
