"""Proof page of a flanged lead screw nut: the front view of p.834 and the printed outline dimensions; loaded on demand.

The page prints one front view per flange shape for all sizes, so the overlay is information only.
"""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0834.pdf"
FRONT_VIEW = {"two_hole": [269, 172, 293, 217], "four_hole": [328, 172, 355, 217], "square": [385, 172, 430, 216]}   # PDF points from the top left
STROKE_PT = {"two_hole": .61, "four_hole": .76, "square": .61}


def width(part):
    return part.flange_d if part.shape == "square" else part.across


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=FRONT_VIEW[part.shape], stroke_pt=STROKE_PT[part.shape], size_mm=(width(part), part.flange_d),
                origin_mm=(0, 0), plane="x", at=part.flange_t / 2, pad=.35, schematic=True, source_html="MISUMI 2019 US p.834, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    ours = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    note = f"S1 p.{part.page} table."
    return [dict(item="L1 length", tier=1, printed=part.length, drawing=None, ours=ours(0), tol=.002, note=note),
            dict(item="flange width (Y)", tier=1, printed=width(part), drawing=None, ours=ours(1), tol=.002, note=note),
            dict(item="D1 flange (Z)", tier=1, printed=part.flange_d, drawing=None, ours=ours(2), tol=.002, note=note)]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.834 prints one front view per flange shape for all sizes; no drawing match is claimed.",
            "The threaded hole is a plain bore at d minus the pitch; no minor diameter is printed.",
            "Square flange: the corners are arcs of the D1 circle; the page draws them rounder and prints no radius.",
            "The printed mass is given without a density, so there is no mass check."]
