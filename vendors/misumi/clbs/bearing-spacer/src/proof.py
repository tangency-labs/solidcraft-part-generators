"""Proof page of a spacer: the end view of p.1064 (one schematic for all sizes) and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_1064.pdf"
END_VIEW = [459, 185, 495, 220]        # PDF points: the end view beside the "Negative Tolerance" drawing of the outer ring
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    outer = sum(part.outer_limits) / 2
    return dict(url=URL, page=0, clip=END_VIEW, stroke_pt=STROKE_PT, size_mm=(outer, outer), origin_mm=(0, 0), plane="x",
                at=part.length / 2, pad=.35, schematic=True, source_html="MISUMI 2019 US p.1064, outer ring, end view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    span = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    rows = []
    for item, bounds, axis in (("L length", part.length_limits, 0), ("D outer diameter", part.outer_limits, 1)):
        low, high = bounds
        rows.append(dict(item=item, tier=1, printed=round((low + high) / 2, 6), drawing=None, ours=span(axis),
                         tol=round((high - low) / 2, 6), note=f"S1 p.1064 and p.1065: printed limits {low:.6g} to {high:.6g} mm; the middle is shown."))
    return rows


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.1064 prints one end view for all sizes, scaled here to this size's D; its bore does not follow the size, so no "
            "drawing match is claimed.",
            "No weight or density is printed on the page, so there is no mass check."]
