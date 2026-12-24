"""Proof page of a spacer: the round flange view of p.384 (one schematic for all sizes) and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0384.pdf"
VIEWS = {"round": [211, 634, 262, 684], "square": [284, 634, 335, 685], "compact": [367, 641, 408, 691]}      # PDF points, p.384 is the left page
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=VIEWS[part.shape], stroke_pt=STROKE_PT, size_mm=tuple(float(v) for v in part.across), origin_mm=(0, 0),
                plane="x", at=part.thickness / 2, pad=.35, schematic=True, source_html=f"MISUMI 2019 US p.384, {part.shape} flange")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    span = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    names = {"round": ("H, Y", "H, Z"), "square": ("W, Y", "W, Z"), "compact": ("D+5.9", "H")}[part.shape]
    rows = [("T thickness", part.thickness, 0), (names[0], part.across[0], 1), (names[1], part.across[1], 2)]
    return [dict(item=item, tier=1, printed=printed, drawing=None, ours=span(axis), tol=.005, note="S1 p.384") for item, printed, axis in rows]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.384 prints one view per flange shape for all sizes, so no drawing match is claimed.",
            "The square flange is drawn with its corners up and down; the part has its flats across Y and Z, turned by 45 degrees.",
            "No weight or density is printed on the page, so there is no mass check."]
