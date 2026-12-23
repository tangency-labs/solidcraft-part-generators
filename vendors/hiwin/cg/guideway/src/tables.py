"""Reproduce the design tables from the cited catalog data."""
import csv
from .guideway import DATA, BLOCKS, SHAPES, SIZES


def _rows(name):
    with (DATA / name).open(newline='') as stream:
        return list(csv.reader(stream))


def sizes():
    """Per size: the square block width and the flange block height, which draw the end caps."""
    return [['size', 'cap_w', 'cap_top']] + [[s, BLOCKS[f'CGH{s}CA']['W'], BLOCKS[f'CGW{s}CC']['H']] for s in SIZES]


def shapes():
    head, *rows = _rows('shape.csv')
    square = SHAPES['CGH']
    out = [head[:-3]]
    for row in rows:
        row = dict(zip(head, row))
        row['chamfer_w'] = square['chamfer_w']
        row['right_step_h'] = row['right_step_h'] if row['family'] != 'CGW' else square['right_step_h']
        row['wing_w'], row['wing_h'] = SHAPES['CGW']['wing_w'], SHAPES['CGW']['wing_h']
        out.append([row[k] for k in head[:-3]])
    return out


def tables(design):
    return {'blocks.csv': _rows('blocks.csv'), 'rails.csv': _rows('rails.csv'), 'lengths.csv': _rows('lengths.csv'),
            'sizes.csv': sizes(), 'shapes.csv': shapes(), 'center.csv': _rows('center-holes.csv')}
