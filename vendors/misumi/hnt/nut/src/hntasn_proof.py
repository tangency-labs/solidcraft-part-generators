"""HNTASN8 proof hooks: the HNTA8 side drawing (one artwork serves every HNTA type), the HNTASN8 printed row."""
from . import hnta_proof as h
from .hntasn import parse

DRAWINGS = {'8': h.DRAWINGS['8']}


def drawing(code):
    return h.drawing(code, parse)


def outline(code, pdf, spec):
    return h.outline(code, pdf, spec, parse)


def dimensions(code, props, drw):
    return h.dimensions(code, props, drw, parse)


def independent(code, props, build):
    return []  # Neither mass nor density is published on this page.


def notes(code, props, drw):
    return ['No independent mass or density is printed.',
            'The page draws one HNTA side view for every HNTA type, scaled to the HNTA8 thickness T = 6.5; HNTASN8 prints T = 6.0. The printed T wins, so the thickness of the drawing and of this part differ by 0.5 mm by construction.',
            f"The side artwork is not drawn to one scale: scaled to the printed width, its x/y scale ratio is {drw.get('scale_x_vs_y', 1.0):.2f} "
            '(1.00 would be true to scale). That ratio, not the model, is what moves the outline distance; the outline row is a declared diagnostic gap.',
            'Flanks and rounds are the HNTA8 drawn-only values (data/hnta-outline.csv, read once), with the one HNTA8 tip back-solve (measured 0.296566, used 0.19 within uncertainty 0.118109). Nothing else adjusted.',
            'Nominal cylindrical thread hole only. Helices, lead-in and coating thickness not modelled. Needs review.']
