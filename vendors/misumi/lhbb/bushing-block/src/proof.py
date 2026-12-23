"""Proof page of a linear bushing block: the Double end view of p.400 (one drawing for all sizes) and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0400_001.pdf"
END_VIEW = [216, 163, 270, 200]        # PDF points: the end view of the Double type
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=END_VIEW, stroke_pt=STROKE_PT, size_mm=(part.width, part.height), origin_mm=(0, part.h - part.height / 2),
                plane="x", at=0, pad=.35, schematic=True, source_html="MISUMI 2019 US p.400, Double type, end view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])
