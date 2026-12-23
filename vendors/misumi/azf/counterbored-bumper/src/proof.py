"""Proof of a bumper or a collar against MISUMI 2019 US pp.2580-2581: the page's sections, one dimension line per letter, loaded on demand.

Where each letter ends on the page: src/check.py. The bumper is shown as the page draws it, the counterbore (x = L) at the top; the collar
with its flange (x = 0) at the left. Points in PDF page points, top-left origin; p.2580 is the left half of the page, p.2581 the right half.
"""
from runtime.proof.views import Body, View, only, rows

from .catalogue import TYPES, parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2580.pdf"
# (clip of the section outline, its line width, clip of the picture beside our view)
SECTIONS = {"standard": ([364, 126, 416, 184], .567, (355, 100, 440, 195)),
            "precision": ([456, 127, 508, 185], .567, (447, 100, 530, 197)),
            "resistant": ([952, 102, 989, 146], .415, (940, 86, 1000, 153)),
            "collar": ([234, 642, 269, 686], .784, (212, 636, 322, 732))}


def _section(part):
    return SECTIONS[TYPES[part.part_type]["grade"] if hasattr(part, "counterbore_d") else "collar"]


def drawing(code):
    """One schematic section serves every size, so the overlay on our end face is information only."""
    part = parse(code)
    clip, stroke, _ = _section(part)
    wide = (part.outer_d, part.height) if hasattr(part, "counterbore_d") else (part.length, part.flange_d)
    return dict(url=URL, page=0, clip=clip, stroke_pt=stroke, size_mm=wide, origin_mm=(0, 0), plane="x", at=0, pad=.6, schematic=True,
                source_html=f"MISUMI 2019 US p.{part.page}, section")


def _measured(build):
    """The end faces, the step between them, and the (inner, outer) radius at each end."""
    body = Body(build["faces"], build["edges"])
    start, step, end = only(body.planes("x"), 3, "two end faces and one step")
    radii = [only(sorted({round(c.r, 6) for c in body.circles("x", x)}), 2, "two circles on an end face") for x in (start, end)]
    return body, start, step, end, *radii


def views(code, build):
    part = parse(code)
    body, start, step, end, first, last = _measured(build)
    page = f"US p.{part.page}"
    clip = _section(part)[2]
    if hasattr(part, "counterbore_d"):
        view = View("section", f"section, p.{part.page}: the counterbore opens at the top (x = L).", "y", "x", clip)
        view.draw(body)
        (hole, _), (wide, outer) = first, last
        view.span("G", "counterbore, open at the top", (end, -wide, 0), (end, wide, 0), "above", part.counterbore_d, page)
        view.span("D", "outside walls", (end, -outer, 0), (end, outer, 0), "above", part.outer_d, page, row=1)
        view.span("V", "through hole, open at the bottom", (start, -hole, 0), (start, hole, 0), "below", part.hole_d, page)
        view.span("H", "bottom face to the floor of the counterbore", (start, first[1], 0), (step, wide, 0), "right", part.floor, page)
        view.span("L", "end face to end face", (start, first[1], 0), (end, outer, 0), "right", part.height, page, row=1)
        return [view]
    view = View("section", f"section, p.{part.page}: the flange is at the left (x = 0).", "x", "z", clip)
    view.draw(body)
    (_, flange), (bore, sleeve) = first, last
    view.span("h", "outside of the flange", (start, 0, -flange), (start, 0, flange), "left", part.flange_d, page)
    view.span("d", "bore", (end, 0, -bore), (end, 0, bore), "right", part.bore_d, page)
    view.span("D", "outside of the sleeve", (end, 0, -sleeve), (end, 0, sleeve), "right", part.sleeve_d, page, row=1)
    view.span("T", "end face to the far face of the flange", (start, 0, -flange), (step, 0, -flange), "below", part.flange_t, page)
    view.span("H", "far face of the flange to the other end", (step, 0, -sleeve), (end, 0, -sleeve), "below", part.sleeve_l, page)
    view.span("L", "end face to end face", (start, 0, -flange), (end, 0, -sleeve), "below", part.length, page, row=1)
    return [view]


def dimensions(code, props, drw, build):
    return rows(views(code, build))


def independent(code, props, build):
    return []                     # no weight or density is printed on these pages


def notes(code, props, drw):
    return ["The page prints one section for all sizes, so no drawing match is claimed; the overlay of our end face on it is information only.",
            "The nominal sizes are drawn. The printed tolerances are listed by the spec check.",
            "No weight or density is printed on the page, so there is no mass check."]
