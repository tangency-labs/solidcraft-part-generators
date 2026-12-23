"""Proof page of a hinge: the front view of its type on p.2940 or p.2941 and the printed overall dimensions; loaded on demand."""
from .catalogue import DRAWING, parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2940.pdf"
# family: clip in PDF points, stroke width, the size the figure is drawn at (None: at no listed size)
VIEWS = {"slotted-hinge": ([300, 114, 366, 177], .567, "8"), "heavy-hinge": ([295.5, 365, 355, 424.5], .567, None),
         "aluminum-hinge": ([893, 178, 933.5, 187], .425, "8"), "cast-hinge": ([898.5, 402.5, 935.5, 455], .567, "6")}
MIXED = ([1038, 402.5, 1070.5, 455], .567, "6-5")


def _view(part):
    if part.part_type.startswith("HHPND"):
        return MIXED
    return VIEWS[part.design.removesuffix("-left").removesuffix("-right")]


def drawing(code):
    part = parse(code)
    clip, stroke, _ = _view(part)
    end_view = part.design.startswith("aluminum")        # its front view shows the halves pulled apart
    left = part.half("left").reach
    size = (part.W, part.axis_h + part.knuckle_r) if end_view else (part.W, part.L + part.cap)
    return dict(url=URL, page=0, clip=clip, stroke_pt=stroke, size_mm=size, origin_mm=(part.W / 2 - left, size[1] / 2), plane="y" if end_view else "z",
                at=part.L / 4 if end_view else part.leaf_t / 2, pad=.3, schematic=True,
                source_html=f"MISUMI 2019 US p.{part.page}, {'end' if end_view else 'front'} view" + (", left-hand type" if part.hand != "none" else ""))


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    boxes = {b["name"]: b["bbox"] for b in build["properties"]["bodies"]} if build else {}
    left, right = part.half("left"), part.half("right")
    lo = boxes[left.name]["min"][0] if boxes else None
    hi = boxes[right.name]["max"][0] if boxes else None
    rows = [("W, outer edge to outer edge", part.W, hi - lo if boxes else None),
            (f"hinge axis to the outer edge of the left body ({left.name})", left.reach, -lo if boxes else None),
            (f"hinge axis to the outer edge of the right body ({right.name})", right.reach, hi),
            ("back face to the top of the knuckle", part.axis_h + part.knuckle_r, boxes[left.name]["max"][2] if boxes else None)]
    return [dict(item=item, tier=1, printed=printed, drawing=None, ours=ours, tol=.005, note=f"S1 p.{part.page}") for item, printed, ours in rows]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    part = parse(code)
    at = _view(part)[2]
    out = [f"S1 p.{part.page} draws one figure for all sizes, at the size of No. {at}." if at else
           f"S1 p.{part.page} draws one figure for all sizes, at the proportions of none of them.",
           "The page draws knuckles, pin and gaps over the section shown here, so no drawing match is claimed.",
           "No density is printed on the page, so there is no mass check."]
    if part.hand == "right":
        out.append("The page draws the left-hand type only; the right-hand type is its mirror image.")
    if part.cap:
        out.append(f"The cap above the leaves, ({DRAWING['cast_cap']}), is a reference dimension.")
    return out
