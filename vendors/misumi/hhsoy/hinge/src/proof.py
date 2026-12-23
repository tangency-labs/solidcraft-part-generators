"""Proof page of a hinge: the front view of its figure on p.3260 and the printed overall dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_3260_001.pdf"
# design: clip of the front view in PDF points, stroke width, the size the figure is drawn at
VIEWS = {"offset-hinge": ([225, 115, 281, 178], .71, "40"), "long-offset-hinge": ([365, 116, 414, 188], .71, "75"),
         "stepped-hinge": ([207, 312, 256, 362], .71, "No. 6"), "double-stepped-hinge": ([439, 312, 482, 376], .71, "5"),
         "spring-hinge": ([236, 511, 282, 572], .71, "51"), "small-spring-hinge": ([236, 511, 282, 572], .71, "51"),
         "torque-hinge": ([830, 121, 910, 192], .57, "No. 3"), "adjustable-torque-hinge": ([856, 462, 922, 528], .57, "No. 8")}


def drawing(code):
    part = parse(code)
    clip, stroke, _ = VIEWS[part.design]
    size = (part.W, part.L)
    return dict(url=URL, page=0, clip=clip, stroke_pt=stroke, size_mm=size, origin_mm=(part.W / 2, part.L / 2), plane="z",
                at=part.bodies[0].holes[0].z1 / 2 if part.bodies[0].holes else 0.25, pad=.3, schematic=True,
                source_html=f"MISUMI 2019 US p.{part.page}, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    boxes = [b["bbox"] for b in build["properties"]["bodies"] if b["name"] != "Pin"] if build else []
    width = max(b["max"][0] for b in boxes) - min(b["min"][0] for b in boxes) if boxes else None
    length = max(b["max"][1] for b in boxes) - min(b["min"][1] for b in boxes) if boxes else None
    rows = [("W, outer edge to outer edge", part.W, width), ("L, lower to upper end", part.L, length)]
    return [dict(item=item, tier=1, printed=printed, drawing=None, ours=ours, tol=.005, note=f"S1 p.{part.page}") for item, printed, ours in rows]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    part = parse(code)
    return [f"S1 p.{part.page} draws one figure for all sizes of the design, at the size of {VIEWS[part.design][2]}.",
            "The page draws knuckles, pin and springs over the section shown here, so no drawing match is claimed.",
            "No density is printed on the page, so there is no mass check."]
