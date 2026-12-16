"""Validated end-view references; model comparisons remain unavailable.

The three family drawings are schematic end projections including the rail,
end caps and grease fitting. They are not a bare block center section.
Importing these references requires only the standard library.
"""
import csv
from .guideway import BLOCKS, DATA, parse

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
with (DATA / 'endviews.csv').open(newline='') as stream:
    ENDVIEWS = {row['model']: row for row in csv.DictReader(stream)}

DRAWINGS = {
    key: dict(url=URL, page=int(row['page']) + 2,
              clip=[float(v) for v in row['clip'].split(',')],
              stroke_pt=float(row['stroke_pt']),
              size_mm=(float(BLOCKS[key]['W']), float(BLOCKS[key]['H'])),
              origin_mm=(0, float(BLOCKS[key]['H'])/2))
    for key, row in ENDVIEWS.items()
}


def drawing(code):
    parse(code)
    raise ValueError('GAP: end-view references are validated, but no matching model end projection is available')


def notes(code, props, drw):
    part = parse(code)
    result = [
        'GAP: no outline proof. No drawn-only geometry measured or back-solved.',
        'GAP: the supplied chapter gives masses but no material density. No density fitted to model volume.',
    ]
    if part.block:
        row = ENDVIEWS[part.block]
        result.append(
            f"Printed p.{row['page']} end view: x scale {row['scale_x_pt_mm']} pt/mm "
            f"from W, y scale {row['scale_y_pt_mm']} pt/mm from H; "
            f"x/y scale ratio {row['scale_x_vs_y']}. "
            f"Conservative half-stroke uncertainty {row['half_stroke_mm']} mm. "
            'Reused schematic artwork; printed labels win. The view includes the rail and end hardware; '
            'a bare block center section is not a like-for-like comparison.')
    return result
