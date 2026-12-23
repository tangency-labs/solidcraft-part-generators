"""Proof page of a round magnet: the printed end view of its block on p.2474 (one schematic for all sizes) and the printed
dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2474.pdf"
END_VIEWS = {"HXNJ": [176, 505, 208, 537], "RHXN": [187, 614, 219, 646]}   # PDF points: the circle view of each drawing
NICKEL_VIEW = [197, 96, 232, 130]
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=END_VIEWS.get(part.part_type, NICKEL_VIEW), stroke_pt=STROKE_PT, size_mm=(part.D, part.D),
                origin_mm=(0, 0), plane="z", at=part.L / 2, pad=.35, schematic=True,
                source_html="MISUMI 2019 US p.2474, round magnets, end view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    span = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    rows = []
    for item, bounds, axis in (("D outer diameter", part.d_limits, 0), ("L length", part.l_limits, 2)):
        low, high = bounds
        rows.append(dict(item=item, tier=1, printed=round((low + high) / 2, 6), drawing=None, ours=span(axis),
                         tol=round((high - low) / 2, 6), note=f"S1 p.2474: printed limits {low:.6g} to {high:.6g} mm; the nominal is drawn."))
    return rows


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.2474 prints one end view for all sizes of a block, scaled here to this size's D, so no drawing match is claimed.",
            "No weight or density is printed on the page, so there is no mass check."]
