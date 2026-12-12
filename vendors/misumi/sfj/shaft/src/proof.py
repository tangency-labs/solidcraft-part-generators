"""Proof notes for the draft; no unmeasured drawing scale is claimed.

Vector calibration and drawing clips are unfinished. Deliberately refuse proof
construction until those are independently measured instead of inventing clips.
"""
from .shaft import parse
DRAWINGS = {}


def drawing(code):
    parse(code)
    raise ValueError('GAP: vector drawing calibration and per-size overlays are unfinished')


def notes(code, props, drw):
    parse(code)
    return ['End chamfers not modelled; only a maximum is printed.',
            'General tolerances reference p.198, outside supplied pages.',
            'No mass is printed on pp.202–203; no density or mass check invented.',
            'No outline scale or distance is claimed until vector calibration is complete.']
