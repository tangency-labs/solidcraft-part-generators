"""Proof page of a fixing plate: the front view of p.384 (one schematic for all sizes) and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0384.pdf"
FRONT = [149, 90, 167, 118]           # PDF points: the plate in the front view, left page
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=FRONT, stroke_pt=STROKE_PT, size_mm=(float(part.width), float(part.side)),
                origin_mm=(0, part.top - part.side / 2), plane="x", at=part.thickness / 2, pad=.35, schematic=True,
                source_html="MISUMI 2019 US p.384, fixing plate, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    row = lambda item, printed, ours: dict(item=item, tier=1, printed=printed, drawing=None, ours=ours, tol=.005, note="S1 p.384")
    return [row("t thickness", part.thickness, box["max"][0] - box["min"][0] if box else None),
            row("W width", part.width, box["max"][1] - box["min"][1] if box else None),
            row("H bushing axis to the far edge", part.top, box["max"][2] if box else None),
            row("B side edge", part.side, box["max"][2] - box["min"][2] if box else None)]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.384 prints one front view for all sizes, so no drawing match is claimed.",
            "The page prints one mass for each group of sizes (1.0, 1.1 and 2.5 g), so it is not used as a check."]
