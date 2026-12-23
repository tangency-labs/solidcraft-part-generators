"""Proof page: the rail end face at x = 0 over the rail in the p.620 end view, which is the H13 size at true scale; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0620_001.pdf"
END_VIEW = [181, 274, 239, 304]                  # PDF points: block and rail from the end
RAIL = [197.4, 287.0, 222.4, 303.0]              # PDF points: the rail alone
STROKE_PT = .567


def drawing(code):
    size = parse(code).size
    return dict(url=URL, page=0, clip=END_VIEW, rail=RAIL, stroke_pt=STROKE_PT, size_mm=(size["W1"], size["H1"]), origin_mm=(0, size["H1"] / 2),
                plane="x", at=0, pad=.3, schematic=True, source_html="MISUMI 2019 US p.620, end view (the H13 size)")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    x0, y0, x1, y1 = spec["rail"]
    paths = [p for p in dr.page_paths(str(pdf), spec["page"])
             if all(x0 <= q[0] <= x1 and y0 <= q[1] <= y1 for item in p["items"] for q in item[1:])]
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"], paths=paths)


def dimensions(code, props, drw, build=None):
    size = parse(code).size
    x0, x1, y0, y1 = props["bbox"]
    return [dict(item=item, tier=1, printed=printed, drawing=None, ours=ours, tol=.005, note="S1 p.620; rail end face at x = 0")
            for item, printed, ours in (("W1 rail width", size["W1"], x1 - x0), ("H1 rail height", size["H1"], y1 - y0))]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    size = parse(code).size
    return ["S1 p.620 draws one guide for all sizes, the H13 size at true scale; for the other sizes the overlay is information only.",
            "The ball grooves on the rail sides are drawn without dimensions and not modeled, so no outline match is claimed.",
            "The blocks are not in this section; their printed dimensions are rows of the spec check.",
            f"S1 p.620 prints {size['block_kg']} kg per block and {size['rail_kgm']} kg/m for the rail; grooves, balls and end caps are not "
            "modeled and no density is printed, so there is no mass check."]
