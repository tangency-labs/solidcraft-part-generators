"""Proof page of a perpendicular post clamp: the drawing of its type on pp.2260-2261 and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2260.pdf"
# PDF points: the A by B view of the equal, unequal and T-shaped drawings.
VIEWS = {"equal": [196, 493, 357, 658], "unequal": [362, 493, 500, 658], "t": [812, 525, 965, 640]}


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=VIEWS[part.family], stroke_pt=.57, size_mm=(part.a, part.b), origin_mm=(part.a / 2 - part.e, 0),
                plane="z", at=0, pad=.35, schematic=True, source_html=f"MISUMI 2019 US p.{part.page}, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])
