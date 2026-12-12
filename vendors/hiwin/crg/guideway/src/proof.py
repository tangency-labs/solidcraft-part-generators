"""No vector comparison is claimed before crop and stroke validation."""
from .guideway import parse

DRAWINGS = {}

def drawing(code):
    part = parse(code)
    raise ValueError(f"GAP: p.{part.spec['page']} end-view crop, strokes and two-axis scale not validated")

def notes(code, section, drawing):
    part = parse(code)
    return [f"Catalogue block dimensions: printed p.{part.spec['page']}; envelope only.",
            'GAP: no drawing scale ratio measured; no drawn-only values or back-solving used.',
            'GAP: block mass has no stated, cited density; rolling internals are not modelled.']
