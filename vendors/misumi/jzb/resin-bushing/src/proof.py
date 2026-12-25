"""Proof page of a polyacetal bushing: the end view of p.463 (one schematic for all sizes) and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0462.pdf"
VIEWS = {"JZB": [753.5, 616.5, 791.5, 654.5], "JZF": [898.5, 609.5, 952.5, 663.5]}        # PDF points, right page
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    outer = float(part.flange_d) if part.shoulder else sum(part.outer_limits) / 2
    return dict(url=URL, page=0, clip=VIEWS[part.part_type], stroke_pt=STROKE_PT, size_mm=(outer, outer), origin_mm=(0, 0), plane="x",
                at=part.flange_t / 2 if part.shoulder else part.length / 2, pad=.35, schematic=True,
                source_html=f"MISUMI 2019 US p.463, {part.part_type}, end view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    span = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    row = lambda item, printed, axis, tol, note: dict(item=item, tier=1, printed=printed, drawing=None, ours=span(axis), tol=tol, note=note)
    if part.shoulder:
        return [row("T + L", part.flange_t + part.length, 0, .005, "S1 p.463: the sum of two printed values"),
                row("F shoulder diameter", part.flange_d, 1, .005, "S1 p.463")]
    low, high = part.outer_limits
    return [row("L length", part.length, 0, .005, "S1 p.463"),
            row("D outside diameter", round((low + high) / 2, 6), 1, round((high - low) / 2, 6), "S1 p.463: the middle of the printed limits")]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.463 prints one end view per type for all sizes, so no drawing match is claimed.",
            "No weight or density is printed on the page, so there is no mass check."]
