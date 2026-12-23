"""Proof page: the nut end view of p.850, or the bracket front view of p.851, and printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0850.pdf"
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    if part.part_type == "MSSRH":
        b = part.bracket
        clip, size, html = [905, 345, 980, 395], (b["B"], b["T"]), "MISUMI 2019 US p.851, nut bracket, front view"
        at = 0.5
    else:
        clip, size, html = [456, 130, 505, 196], (part.nut["B"], part.nut["H"]), "MISUMI 2019 US p.850, nut end view"
        at = 0.5
    return dict(url=URL, page=0, clip=clip, stroke_pt=STROKE_PT, size_mm=size, origin_mm=(0, 0), plane="x", at=at, pad=.35,
                schematic=True, source_html=html)


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    boxes = {b.get("name"): b["bbox"] for b in build["properties"]["bodies"]} if build else {}
    if part.part_type == "MSSRH":
        wanted = [("L", "Bracket", 0, part.bracket["L"]), ("B", "Bracket", 1, part.bracket["B"]), ("T", "Bracket", 2, part.bracket["T"])]
    else:
        wanted = [("A", "Nut", 0, part.nut["A"]), ("B", "Nut", 1, part.nut["B"]), ("H", "Nut", 2, part.nut["H"])]
        if part.length:
            wanted.append(("L", "Screw", 0, part.length))
    rows = []
    for item, body, axis, printed in wanted:
        box = boxes.get(body)
        rows.append(dict(item=item, tier=1, printed=printed, drawing=None,
                         ours=box["max"][axis] - box["min"][axis] if box else None, tol=1e-3, note="S850: printed."))
    return rows


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["The catalog draws one schematic for all sizes, so no drawing match is claimed.",
            "The page prints no mass for the stepped types, so there is no mass check."]
