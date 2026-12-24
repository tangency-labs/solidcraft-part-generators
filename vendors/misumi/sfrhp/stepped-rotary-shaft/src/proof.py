"""Proof page of a stepped rotary shaft: the end view of p.870 (one schematic for all sizes) and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0870_002.pdf"
END_VIEW = [254, 262, 294, 304]        # PDF points: the end view at the right of the drawing
STROKE_PT = .765


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=END_VIEW, stroke_pt=STROKE_PT, size_mm=(part.d, part.d), origin_mm=(0, 0), plane="x",
                at=part.step_l + part.length - 1, pad=.35, schematic=True, source_html="MISUMI 2019 US p.870, end view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    span = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    return [dict(item=item, tier=1, printed=value, drawing=None, ours=span(axis), tol=.005, note=note)
            for item, value, axis, note in (("(Y) overall length", round(part.step_l + part.length, 6), 0, "S1 p.870: F + L of the code"),
                                            ("D shaft diameter", part.d, 1, "S1 p.870: nominal D"))]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.870 prints one end view for all sizes, scaled here to this size's D; no drawing match is claimed.",
            "No weight or density is printed on the page, so there is no mass check."]
