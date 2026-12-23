"""Proof page of a nut: the front view of p.1061 (one schematic for all sizes) and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_1060.pdf"
FRONT_VIEW = [905, 440, 960, 512]       # PDF points: the front view of the Fine U Nuts drawing
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=FRONT_VIEW, stroke_pt=STROKE_PT, size_mm=(part.outer, part.outer), origin_mm=(0, 0), plane="x",
                at=part.body / 2, pad=.35, schematic=True, source_html="MISUMI 2019 US p.1061, fine U nuts, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    """H from the inserted body. The bounding box across the axis ends at the slots, so D is left to the spec check."""
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    return [dict(item="H overall height", tier=1, printed=part.height, drawing=None, ours=box["max"][0] - box["min"][0] if box else None,
                 tol=.002, note=f"S1 p.1061: printed {part.height:g} +-{part.height_tol:g} mm; the nominal value is drawn.")]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.1061 prints one front view for all sizes, scaled here to this size's D; its slots and circles do not follow the size, so "
            "no drawing match is claimed.",
            "D, D1, d, T, S, h, the 30 degree chamfer and the thread hole are measured in the spec check.",
            "The clamp opening and the friction ring are appearance only: the page gives them no size.",
            "No weight is printed for these nuts, so there is no mass check."]
