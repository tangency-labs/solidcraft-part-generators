"""Proof page of a resin washer: the end view of p.465 (one schematic for all sizes) and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0464.pdf"
VIEW = [786.5, 631, 832.7, 677.2]        # PDF points, right page
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=VIEW, stroke_pt=STROKE_PT, size_mm=(float(part.outer),) * 2, origin_mm=(0, 0), plane="x",
                at=part.thickness / 2, pad=.35, schematic=True, source_html="MISUMI 2019 US p.465, JZW, end view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    span = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    row = lambda item, printed, axis: dict(item=item, tier=1, printed=printed, drawing=None, ours=span(axis), tol=.005, note="S1 p.465")
    return [row("T thickness", part.thickness, 0), row("D outside diameter", part.outer, 1)]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.465 prints one end view for all sizes, so no drawing match is claimed. It shows the gate cut, which the model leaves out.",
            "No weight or density is printed on the page, so there is no mass check."]
