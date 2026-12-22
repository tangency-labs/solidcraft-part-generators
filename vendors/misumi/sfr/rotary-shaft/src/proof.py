"""Proof of a D5 rotary shaft against MISUMI 2019 US pp.854-855: the page's views from the measured faces and edges, one line per letter.

Where each letter ends on the page:
  p.854  L end face to end face; D outside of the cylinder; 2-C0.5 the edge of both end faces
  p.855  Set Screw Flat (FC): FC end face to the near edge of the flat, G from there to its far edge, H flat to the full circle beside it
The shaft lies along X from x = 0; the flat faces +Y.
"""
import math

from runtime.proof.views import Body, View, only, rows

from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0854.pdf"
# Views in page points of the PDF's one page: p.854 on the left, p.855 on the right.
SIDE, END = (140, 224, 306, 284), (299, 233, 333, 270)
FLAT_END, FLAT_SIDE = (760, 423, 781, 447), (780, 423, 827, 447)
# Both legs of the drawn end chamfer are 2.27 pt where D5 is 22.68 pt: 0.500 mm. The page prints C0.5 and no angle.
DRAWN_CHAMFER_LENGTH = .5


def drawing(code):
    part = parse(code)
    # The section is the edge where the end chamfer meets the cylinder: the drawn circle is D, the end face itself is smaller.
    return dict(url=URL, page=0, clip=[303.4, 239.4, 328.3, 264.2], stroke_pt=.567, size_mm=(part.size, part.size),
                plane="x", at=part.chamfer, pad=.35, source_html=f'MISUMI 2019 US p.{part.page}, end view (<a href="{URL}">PDF</a>)')


def views(code, build):
    part = parse(code)
    body = Body(build["faces"], build["edges"])
    page, flat_page = f"US p.{part.page}", f"US p.{part.flat_page}"
    across = body.planes("x")
    x0, x1 = across[0], across[-1]
    shaft = only([w for w in body.walls("x")], 1, "the shaft's cylinder")[0]
    r, first, last = shaft.r, *body.reach(shaft)
    discs = [only([c for c in body.circles("x", x) if c.coaxial(shaft)], 1, "the edge of an end face")[0].r for x in (x0, x1)]

    side = View("side", f"side view, p.{part.page}.", "x", "-z", SIDE)
    side.draw(body)
    side.span("L", "end face to end face", (x0, 0, discs[0]), (x1, 0, discs[1]), "below", part.length, page)
    side.span("D", "outside of the cylinder", (last, 0, -r), (last, 0, r), "right", part.size, page + "; nominal, the tolerance band is not modeled")
    for name, end, edge, disc, away in (("left", x0, first, discs[0], -30), ("right", x1, last, discs[1], 30)):
        side.leader("C", f"{name} end chamfer, from the cylinder down to the edge of the end face", ((end + edge) / 2, 0, -(r + disc) / 2),
                    (away, -28), r - disc, part.chamfer, page + ", 2-C0.5")
        side.value("C", f"{name} end chamfer, along the shaft", abs(edge - end), None, page + "; drawn as long as it is deep, no angle printed",
                   tier=2, drawing=DRAWN_CHAMFER_LENGTH)
    end = View("end", f"end view, p.{part.page} (the page puts no letter on it).", "y", "z", END)
    end.draw(body)
    out = [side, end]
    if part.fc is None:
        return out

    depth = only(body.planes("y"), 1, "the set screw flat")[0]
    steps = across[1:-1]
    if len(steps) not in (1, 2):
        raise ValueError(f"proof view: a flat has one or two end faces inside the shaft, {len(steps)} measured")
    start, stop = steps[0], steps[1] if len(steps) == 2 else x1
    half = math.sqrt(r * r - depth * depth)
    cut = lambda feature: "hidden" if hasattr(feature, "a") else "solid"
    turned = View("flat-end", f"end view of the set screw flat, p.{part.flat_page}.", "y", "-z", FLAT_END)
    turned.draw(body, cut)
    turned.span("H", "flat to the full circle", (start, depth, half), (start, r, 0), "below", part.flat_h, flat_page)
    flat = View("flat-side", f"the set screw flat from its own side, p.{part.flat_page} (the page breaks the shaft off).", "x", "-z", FLAT_SIDE)
    flat.draw(body)
    flat.span("FC", "end face to the near edge of the flat", (x0, 0, discs[0]), (start, depth, half), "below", part.fc, flat_page)
    flat.span("G", "near edge to far edge of the flat", (start, depth, half), (stop, depth, half), "below", part.g, flat_page, row=1)
    return out + [turned, flat]


def dimensions(code, props, drw, build):
    return rows(views(code, build))


def independent(code, props, build):
    return []                     # no mass or density is printed on pp.854-855


def notes(code, props, drw):
    out = ["The overlay is the end view of p.854 scaled to the printed D. It is taken where the end chamfer meets the cylinder (x = C).",
           "The side view is not overlaid: the page draws one length for every L.",
           "D is nominal: the printed h9, h7 and g6 bands, circularity and straightness are not modeled.",
           "C0.5 is printed without an angle. Its depth is compared with the print; its length along the shaft with the drawing, which shows both alike.",
           "No mass or density is printed on these pages; no mass check is made."]
    if parse(code).fc is not None:
        out.append("The square ends of the set screw flat are appearance, approximate: the page draws them so and gives no radius.")
    return out
