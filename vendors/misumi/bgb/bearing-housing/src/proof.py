"""Proof of an L-shaped bearing with housing against MISUMI 2019 US p.991: the page's views from the measured faces and edges.

Where each letter ends on the page:
  side section  T front face of the upright to the back face (retaining ring side)      2 front face to the seat face
                B seat face to the near side of the retaining ring    dh the short bore in the front face    D the seat    d the bearing bore
                S mounting face to the top of the foot    W1 mounting hole axis to the back face    W end of the foot to the back face
                2-d1 the mounting holes
  front view    L side to side    L1 hole axis to hole axis    h mounting face (datum A) to the shaft axis    H mounting face to the top
  alterations   KKC height of the corner chamfer, from the top face down to its lower edge
The shaft axis lies along X; the front face of the upright is x = 0, the back face x = T, the mounting face z = 0.
"""
from runtime.proof.views import Body, View, only, rows

from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0990.pdf"
SIDE, FRONT, CHAMFER = (844, 160, 939, 270), (938, 170, 1044, 270), (903, 660, 955, 720)      # page points
BODIES = ("Housing", "Bearing", "Retaining ring")


def _part(code):
    part = parse(code)
    if part.design != "l-shape":
        raise ValueError(f"{part.code}: the proof drawing is registered for the L-shaped types of US p.991 only")
    if part.alteration == "NA":
        raise ValueError(f"{part.code}: with NA the bearing is not in the housing, so the page's section does not apply; prove the code without it")
    return part


def records(code):
    return {f"{name} {what}": {"command": f"model.{what}", "params": {"body": name}} for name in BODIES for what in ("faces", "edges")}


def drawing(code):
    part = _part(code)
    return dict(url=URL, page=0, clip=[949.8, 181.5, 1015.7, 245.5], stroke_pt=.521, size_mm=(part.L, part.H), origin_mm=(0, part.H / 2),
                plane="x", at=part.T, pad=.35, schematic=True, source_html=f'MISUMI 2019 US p.991, front view (<a href="{URL}">PDF</a>)')


def views(code, build):
    part = _part(code)
    src = f"US p.{part.page}"
    housing, bearing, ring = (Body(build["records"][f"{n} faces"], build["records"][f"{n} edges"]) for n in BODIES)
    foot_end, front, seat, ring_side, _, back = only(housing.planes("x"), 6, "housing faces across the shaft: foot, front, seat, two groove walls, back")
    bottom, foot_top, top = only(housing.planes("z"), 3, "level housing faces: mounting face, foot, top")
    left, right = only(housing.planes("y"), 2, "sides of the housing")
    relief = only(housing.circles("x", front), 1, "the bore in the front face")[0]
    pocket = only(housing.circles("x", back), 1, "the bore in the back face")[0]
    inner, outer = only(sorted(bearing.walls("x"), key=lambda w: w.r), 2, "bore and outside of the bearing")
    bearing_faces = only(bearing.planes("x"), 2, "side faces of the bearing")
    ring_faces = only(ring.planes("x"), 2, "side faces of the retaining ring")
    holes = sorted(only(housing.walls("z"), 2, "mounting holes"), key=lambda w: w.center[1])
    slopes = {}
    for line in housing.lines():
        if all(abs(p[0] - back) < 1e-4 for p in (line.a, line.b)) and abs(line.a[1] - line.b[1]) > 1e-4 and abs(line.a[2] - line.b[2]) > 1e-4:
            slopes.setdefault("left" if line.a[1] + line.b[1] < 0 else "right", []).append(line)
    if set(slopes) != ({"left", "right"} if part.alteration == "KKC" else set()) or any(len(s) != 1 for s in slopes.values()):
        raise ValueError(f"proof view: corner chamfers measured at {sorted(slopes) or 'no corner'} do not fit {part.code}")

    cx, cy, cz = pocket.center
    side = View("side", f"side view in section through the shaft, p.{part.page}. Dashed: the mounting holes.", "x", "z", SIDE)
    side.draw(housing, lambda f: "hidden" if hasattr(f, "r") and f.axis == "z" else "solid")
    side.draw(bearing)
    side.draw(ring)
    at = lambda x, z: (x, 0, z)
    side.span("2", "front face to the seat face", at(front, cz + relief.r), at(seat, cz + pocket.r), "above", part.shoulder, src)
    side.span("B", "seat face to the near side of the retaining ring", at(seat, cz + pocket.r), at(ring_faces[0], cz + pocket.r), "above", part.B,
              src + "; nominal, +0.1/0 is not modeled", row=1)
    side.span("T", "front face to the back face", at(front, top), at(back, top), "above", part.T, src, row=2)
    side.span("dh", "bore in the front face", at(front, cz - relief.r), at(front, cz + relief.r), "left", part.dh, src, row=1)
    side.span("S", "mounting face to the top of the foot", at(foot_end, bottom), at(foot_end, foot_top), "left", part.S, src)
    side.span("d", "bore of the bearing", at(bearing_faces[1], cz - inner.r), at(bearing_faces[1], cz + inner.r), "right", part.d, src)
    side.span("D", "bearing seat", at(back, cz - pocket.r), at(back, cz + pocket.r), "right", part.D, src + "; nominal, H7 is not modeled", row=1)
    side.span("W1", "mounting hole axis to the back face", at(holes[1].center[0], bottom), at(back, bottom), "below", part.W1, src)
    side.span("W", "end of the foot to the back face", at(foot_end, bottom), at(back, bottom), "below", part.W, src, row=1)
    side.leader("d1", "first mounting hole", (holes[1].center[0], holes[1].center[1], foot_top), (-34, -40), 2 * holes[1].r, part.d1, src + ", 2-d1")
    side.value("d1", "second mounting hole", 2 * holes[0].r, part.d1, src + ", 2-d1")
    side.value("W1", "second mounting hole axis to the back face", back - holes[0].center[0], part.W1, src)
    side.value("B", "seat face to the near wall of the ring groove", ring_side - seat, part.B, src)
    side.value("B", "width of the bearing", bearing_faces[1] - bearing_faces[0], part.B, src)
    side.value("B", "gap between the seat face and the bearing", bearing_faces[0] - seat, 0, src + "; drawn touching")
    side.value("D", "outside of the bearing", 2 * outer.r, part.D, src)

    face = View("front", f"front view from the retaining ring side, p.{part.page}. Dashed: the bore in the front face, the foot and the mounting holes.",
                "y", "z", FRONT)

    def seen(f):
        if hasattr(f, "a"):
            return "hidden" if all(abs(p[2] - foot_top) < 1e-4 for p in (f.a, f.b)) else "solid"
        if f.axis == "z" or abs(f.r - relief.r) < 1e-4:
            return "hidden"
        return "solid" if abs(f.r - pocket.r) < 1e-4 else ""       # the page does not draw the ring groove here
    face.draw(housing, seen)
    face.draw(bearing, lambda f: "solid" if abs(f.r - inner.r) < 1e-4 else "")
    face.span("L", "side to side", (back, left, bottom), (back, right, bottom), "below", part.L, src + "; nominal, +0.2/0 is not modeled", row=1)
    face.span("L1", "hole axis to hole axis", (holes[0].center[0], holes[0].center[1], bottom), (holes[1].center[0], holes[1].center[1], bottom), "below",
              part.L1, src)
    face.span("h", "mounting face to the shaft axis", (back, right, bottom), (back, cy, cz), "right", part.h, src + "; nominal, +-0.02 is not modeled")
    face.span("H", "mounting face to the top", (back, right, bottom), (back, right - (part.kkc if slopes else 0), top), "right", part.H, src, row=1)
    middle = (left + right) / 2
    for name, y, z in (("seat", cy, cz), ("bore in the front face", relief.center[1], relief.center[2]), ("bearing bore", inner.center[1], inner.center[2])):
        face.value("h", f"mounting face to the axis of the {name}", z - bottom, part.h, src)
        face.value("L", f"axis of the {name} from the middle", y - middle, 0, src + "; drawn on the center line")
    face.value("L1", "middle of the holes from the middle of L", (holes[0].center[1] + holes[1].center[1]) / 2 - middle, 0, src + "; drawn on the center line")
    out = [side, face]
    if slopes:
        corner = View("chamfer", f"front view with the KKC alteration, p.{part.page}.", "y", "z", CHAMFER)
        corner.draw(housing, seen)
        corner.draw(bearing, lambda f: "solid" if abs(f.r - inner.r) < 1e-4 else "")
        for name, (line,) in sorted(slopes.items(), reverse=True):
            low, high = sorted((line.a, line.b), key=lambda p: p[2])
            if name == "right":
                corner.span("KKC", "right corner, top face to the lower edge of the chamfer", low, (back, high[1], top), "right", part.kkc, src)
            else:
                corner.value("KKC", "left corner, top face to the lower edge of the chamfer", top - low[2], part.kkc, src)
            corner.value("KKC", f"{name} corner, across", abs(high[1] - low[1]), part.kkc, src + ": C chamfer (45 degrees), so as wide as it is high")
        out.append(corner)
    return out


def dimensions(code, props, drw, build):
    return rows(views(code, build))


def independent(code, props, build):
    return []                     # no mass or density is printed on p.991


def notes(code, props, drw):
    out = ["The page has one drawing for every bearing size: the overlay is its front view scaled to the printed L and H, for information only.",
           "The overlay section is the back face, x = T: outline and bearing seat. The bearing bore the page shows in this view lies behind it.",
           "The bearing is a plain ring: balls, cage, shields, seals and edge radii are appearance and not modeled.",
           "The thickness, the opening and the groove of the retaining ring have no dimension on the page (appearance, approximate). Only its near side is used, where B ends.",
           "D, h, B and L are nominal: H7, +-0.02, +0.1/0 and +0.2/0 are not modeled.",
           "No mass or density is printed on this page; no mass check is made."]
    if _part(code).alteration == "KKC":
        out.append("The front view of the page shows no corner chamfer; KKC is drawn apart under Alterations, so the overlay differs at both top corners.")
    return out
