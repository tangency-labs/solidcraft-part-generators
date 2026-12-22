"""Proof page of a lock nut: the front view of p.1060 and the printed dimensions; loaded on demand.

The page prints one drawing for all sizes. Its proportions are those of No. 30 (D1 45, d 41, S 5), so only No. 30 is compared with it as a
drawing; for the other sizes the overlay is information only.
"""
import math

from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_1060.pdf"
FRONT_VIEW = [90, 232, 180, 325]       # PDF points from the top left
STROKE_PT = .57
DRAWN_SIZE = "30"


def drawing(code):
    part = parse(code)
    span = math.sqrt(part.outer_d**2 - part.slot_width**2)       # the slots lie on the axes, so the outline is a little less than D1 wide
    return dict(url=URL, page=0, clip=FRONT_VIEW, stroke_pt=STROKE_PT, size_mm=(span, span), origin_mm=(0, 0), plane="x",
                at=part.thickness / 4, pad=.35, schematic=part.size != DRAWN_SIZE, source_html="MISUMI 2019 US p.1060, (1) Bearing Nut, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    ours = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    span = math.sqrt(part.outer_d**2 - part.slot_width**2)
    note = f"S1 p.1060: from D1 {part.outer_d:g} and S {part.slot_width:g}, sqrt(D1^2 - S^2), because the slots lie on the axes."
    return [dict(item="B thickness", tier=1, printed=part.thickness, drawing=None, ours=ours(0), tol=.002, note="S1 p.1060 table."),
            dict(item="width over the slot corners (Y)", tier=1, printed=round(span, 6), drawing=None, ours=ours(1), tol=.002, note=note),
            dict(item="width over the slot corners (Z)", tier=1, printed=round(span, 6), drawing=None, ours=ours(2), tol=.002, note=note)]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.1060 prints one drawing for all sizes, with the proportions of No. 30; for every other size it is scaled to the size's own D1 "
            "and S and no drawing match is claimed.",
            "The inner of the two bore circles is the thread's core diameter and has no printed size: the bore is drawn at M, the outer circle.",
            "The bore chamfers are drawn without a size and are left out.",
            "The reference weight is printed without a density, so there is no mass check."]
