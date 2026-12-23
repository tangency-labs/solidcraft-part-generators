"""Proof page of a mold bearing: the section drawing of its shape on p.1170 (one schematic per shape); loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_1170.pdf"
SECTION = {"A": [242, 184, 269, 263], "B": [321, 184, 349, 263]}          # PDF points: the section between its dimension lines
STROKE_PT = .65


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=SECTION[part.shape], stroke_pt=STROKE_PT, size_mm=(part.width, part.outer),
                origin_mm=(part.width / 2, 0), plane="z", at=0, pad=.35, schematic=True,
                source_html=f"MISUMI 2019 US p.1170, shape {part.shape}")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    """D, B, D1 and B1 from the two inserted bodies; the bearing is the smaller one."""
    part = parse(code)
    boxes = [b["bbox"] for b in build["properties"]["bodies"]] if build else []
    boxes.sort(key=lambda b: b["max"][1] - b["min"][1])
    span = lambda i, axis: boxes[i]["max"][axis] - boxes[i]["min"][axis] if len(boxes) == 2 else None
    rows = [("D over the crown", part.outer, span(-1, 1)), ("B width of the tire", part.width, span(-1, 0)),
            ("D1 outside of the bearing", part.seat, span(0, 1))]
    if part.shape == "B":
        rows.append(("B1 width of the bearing", part.bearing_width, span(0, 0)))
    return [dict(item=item, tier=1, printed=printed, drawing=None, ours=ours, tol=.002, note="S1 p.1170, the nominal value is drawn.")
            for item, printed, ours in rows]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.1170 prints one section per shape for all sizes; it does not follow the size, so no drawing match is claimed.",
            "d, R and r are measured in the spec check.",
            "The bearing is a plain ring: the page prints no size of its inside.",
            "The lip of the tire in shape B is scaled from the drawing, not printed.",
            "No weight is printed, so there is no mass check."]
