"""Proof page: the front views of pp.320 and 321 (one schematic for all sizes) and the printed envelope; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0320.pdf"
# PDF points from the top left: the front view of each type, and its outline width.
VIEWS = {"split-standard": ([392.5, 126.5, 433.3, 181.3], .567), "split-wide": ([369.7, 392.5, 410.5, 447.3], .567),
         "side-slit": ([902.1, 163.1, 964.1, 246.9], .57)}


def drawing(code):
    part = parse(code)
    clip, stroke = VIEWS[part.design]
    top = part.height + part.spec["H1_less_H"]
    return dict(url=URL, page=0, clip=clip, stroke_pt=stroke, size_mm=(part.spec["L"], top), origin_mm=(0, top / 2), plane="x", at=.5, pad=.35,
                schematic=True, source_html=f"MISUMI 2019 US p.{part.spec['page']}, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part, span = parse(code), [None] * 3
    if build:
        boxes = [b["bbox"] for b in build["properties"]["bodies"]]
        span = [max(b["max"][i] for b in boxes) - min(b["min"][i] for b in boxes) for i in range(3)]
    return [dict(item=item, tier=1, printed=printed, drawing=None, ours=ours, tol=.005, note=f"S1 p.{part.spec['page']}")
            for item, printed, ours in (("L overall width", part.spec["L"], span[1]), ("H1 overall height", part.height + part.spec["H1_less_H"], span[2]),
                                        ("T thickness", part.thickness, span[0]))]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["The page prints one front view for all sizes of a type, scaled here to this size's L and H1; its other proportions do not follow the size, "
            "so no drawing match is claimed.",
            "The section is 0.5 mm behind the back face, clear of the screw holes, which the page draws as hidden lines.",
            "No weight or density is printed on the page, so there is no mass check."]
