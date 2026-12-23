"""Proof page: the printed envelope (the pages print one schematic front view for all sizes of a type); loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0304.pdf"
# PDF points from the top left: the front view of each type, and its outline width.
VIEWS = {"shtbt-set-screw": ([394, 120, 437, 162], .567), "shtbt-wide-slit": ([338, 542, 418, 601], .567),
         "shtbt-wide-split": ([897, 544, 977, 603], .567)}


def drawing(code):
    part = parse(code)
    clip, stroke = VIEWS[part.design]
    return dict(url=URL, page=0, clip=clip, stroke_pt=stroke, size_mm=(part.spec["L"], part.spec["H1"]), origin_mm=(0, part.spec["H1"] / 2),
                plane="y", at=0, pad=.35, schematic=True, source_html=f"MISUMI 2019 US p.{part.spec['page']}, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part, span = parse(code), [None] * 3
    if build:
        boxes = [b["bbox"] for b in build["properties"]["bodies"]]
        span = [max(b["max"][i] for b in boxes) - min(b["min"][i] for b in boxes) for i in range(3)]
    return [dict(item=item, tier=1, printed=printed, drawing=None, ours=ours, tol=.005, note=f"S1 p.{part.spec['page']}")
            for item, printed, ours in (("L overall width", part.spec["L"], span[0]), ("H1 overall height", part.spec["H1"], span[2]),
                                        ("T thickness", part.spec["T"], span[1]))]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["The page prints one front view for all sizes of a type, scaled here to this size's L and H1; its other proportions do not follow the size, "
            "so no drawing match is claimed.",
            "The printed mass is not checked: the material density is not printed."]
