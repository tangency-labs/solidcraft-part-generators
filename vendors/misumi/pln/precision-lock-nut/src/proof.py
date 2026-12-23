"""Proof page of a precision lock nut: the front view of p.1062 and the printed dimensions; loaded on demand.

The page prints one drawing for all sizes. Its D, d, M, B, S and m have the proportions of M20. The thick inner circle is the thread's core
diameter, which has no printed size and is not modeled, so the overlay is information only for M20 as well.
"""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_1062.pdf"
FRONT_VIEW = [216, 94, 294, 170]       # PDF points from the top left; wide enough for the control points of the outline's arcs
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    # The section lies between the shoulder and the set-screw holes, through the slots.
    first_hole = (part.boss_h + part.width - part.screw_d) / 2
    return dict(url=URL, page=0, clip=FRONT_VIEW, stroke_pt=STROKE_PT, size_mm=(part.outer_d, part.outer_d), origin_mm=(0, 0), plane="x",
                at=(part.boss_h + first_hole) / 2, pad=.35, schematic=True, source_html="MISUMI 2019 US p.1062, precision lock nuts, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    read = lambda size: dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], size, spec["origin_mm"])
    # dr.outline scales by the control points, and those of the arcs between the slots lie outside the arcs: scale by the arcs themselves.
    spans = [max(axis) - min(axis) for axis in zip(*dr.sample(read(spec["size_mm"])["segments"]))]
    return read(tuple(size * size / span for size, span in zip(spec["size_mm"], spans)))


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    ours = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    row = lambda item, printed, axis: dict(item=item, tier=1, printed=printed, drawing=None, ours=ours(axis), tol=.002, note="S1 p.1062 table.")
    return [row("B width", part.width, 0), row("D outside diameter (Y)", part.outer_d, 1), row("D outside diameter (Z)", part.outer_d, 2)]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.1062 prints one drawing for all sizes, with the proportions of M20, scaled here to this size's D; no drawing match is claimed.",
            "d, the 0.5 mm raised face, M, S, T and the set-screw holes are measured in the spec check.",
            "The thick inner circle is the thread's core diameter and has no printed size: the bore is drawn at M, the thin circle.",
            "The set-screw holes sit in the middle of the outside wall; with three, the others are 110 degrees from the first. Both are measured "
            "from the drawing; not printed dimensions. The page does not draw a nut with two set screws: they are placed opposite each other.",
            "The chamfer on the outer edge of the far end is drawn without a size and is left out.",
            "No weight is printed for these nuts, so there is no mass check."]
