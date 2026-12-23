"""Proof page of a ball screw nut bracket: the end view of p.810 (one drawing for all sizes) and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0810_001.pdf"
END_VIEW = [296, 159, 385, 210]        # PDF points: the end view
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=END_VIEW, stroke_pt=STROKE_PT, size_mm=(part.A, part.B), origin_mm=(0, part.H - part.B / 2),
                plane="x", at=0, pad=.35, schematic=True, source_html="MISUMI 2019 US p.810, end view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])
