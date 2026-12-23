"""Proof page of a lead screw nut: the front view of p.836 and the printed outline dimensions; loaded on demand.

The page prints one front view per flange shape for all sizes, so the overlay is information only.
"""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0836.pdf"
FRONT_VIEW = {"round": [267, 110, 307, 149], "two_hole": [357, 111, 382, 150], "slotted": [427, 341, 464, 378]}   # PDF points from the top left
STROKE_PT = .57


def drawing(code):
    part = parse(code)
    width = part.pilot_d if part.shape == "two_hole" else part.flange_d
    return dict(url=URL, page=0, clip=FRONT_VIEW[part.shape], stroke_pt=STROKE_PT, size_mm=(width, part.flange_d), origin_mm=(0, 0), plane="x",
                at=part.flange_t / 2, pad=.35, schematic=True, source_html="MISUMI 2019 US p.836, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    ours = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    width = part.pilot_d if part.shape == "two_hole" else part.flange_d
    note = f"S1 p.{part.page} table."
    return [dict(item="L1 length", tier=1, printed=part.length, drawing=None, ours=ours(0), tol=.002, note=note),
            dict(item="width across the flange (Y)", tier=1, printed=width, drawing=None, ours=ours(1), tol=.002, note=note),
            dict(item="D1 flange diameter (Z)", tier=1, printed=part.flange_d, drawing=None, ours=ours(2), tol=.002, note=note)]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.836 prints one front view per flange shape for all sizes; no drawing match is claimed.",
            "The threaded hole is a plain bore at d minus the pitch, the diameter the front view draws; it is not printed.",
            "The printed mass is given without a density, so there is no mass check."]
