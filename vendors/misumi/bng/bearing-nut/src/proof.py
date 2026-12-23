"""Proof page of a bearing lock nut: the front view of p.1063 (one schematic per shape for all sizes) and the printed dimensions."""
import math

from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_1062.pdf"
VIEWS = {"square": [1022.6, 154.6, 1062.8, 194.8], "hexagon": [862.6, 479.4, 909.1, 519.6]}     # PDF points, from the top left corner
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    size = (part.corner_d, part.corner_d) if part.form == "square" else (part.flats / math.cos(math.pi / 6), part.flats)
    return dict(url=URL, page=0, clip=VIEWS[part.form], stroke_pt=STROKE_PT, size_mm=size, origin_mm=(0, 0), plane="x",
                at=part.body_w / 2, pad=.35, schematic=True, source_html=f"MISUMI 2019 US p.1063, {part.form} nut, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    span = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    across = ("D over the rounded corners", part.corner_d, 1, .005) if part.form == "square" else ("F across flats", part.flats, 2, .005)
    return [dict(item=item, tier=1, printed=value, drawing=None, ours=span(axis), tol=tol, note="S1 p.1063, printed table.")
            for item, value, axis, tol in (("B thickness", part.width, 0, .005), across)]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.1063 prints one front view per shape for all sizes; it does not follow the size, so no drawing match is claimed.",
            "No weight or density is printed on the page, so there is no mass check."]
