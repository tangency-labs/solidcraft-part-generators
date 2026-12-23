"""Proof page: the nut's Arrow View X-X of p.770 and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0770.pdf"
STROKE_PT = .567
CLIP = {"0802": [384, 402, 428, 475], "1004": [378, 231, 426, 309]}        # PDF points: Arrow View X-X of the size


def drawing(code):
    part = parse(code)
    n = part.nut
    return dict(url=URL, page=0, clip=CLIP[part.size], stroke_pt=STROKE_PT, size_mm=(n["flange_w"], n["flange_h"]), origin_mm=(0, 0),
                plane="x", at=nut_start(part) + n["barrel_l"] + n["flange_l"] / 4, pad=.35, schematic=True,
                source_html=f"MISUMI 2019 US p.770, BSSC(K){part.size}, Arrow View X-X")


def nut_start(part):
    """x of the barrel face: the nut stands in the middle of Y."""
    return part.screw["support_l"] + (part.travel - part.nut["nut_l"]) / 2


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    boxes = {b.get("name"): b["bbox"] for b in build["properties"]["bodies"]} if build else {}
    wanted = [("L overall length", "Screw", 0, part.length), ("Ball thread outer diameter", "Screw", 1, part.d),
              ("Nut length", "Nut", 0, part.nut["nut_l"]), ("Flange width", "Nut", 1, part.nut["flange_w"]),
              ("Flange height", "Nut", 2, part.nut["flange_h"]), ("Collar length", "Collar", 0, part.collar["length"]),
              ("Collar outer diameter", "Collar", 1, part.collar["outer"])]
    rows = []
    for item, body, axis, printed in wanted:
        box = boxes.get(body)
        rows.append(dict(item=item, tier=1, printed=printed, drawing=None, ours=box["max"][axis] - box["min"][axis] if box else None,
                         tol=2e-3, note="S1 p.770: printed."))
    return rows


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["View X-X also shows the end of the screw and a recess around it that has no printed size, so no drawing match is claimed.",
            "The oil inlet's place along the flange is measured from the same page's side view; not a printed dimension.",
            "The page prints no mass, so there is no mass check."]
