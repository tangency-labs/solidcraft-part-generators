"""Proof of a one end stepped, both ends tapped shaft against MISUMI 2019 US p.254: the page's views from the measured faces and edges.

Where each letter ends on the page ("One End Stepped, Both Ends Tapped"):
  F  end face of the step to the shoulder      L  shoulder to the plain end face       (Y)  end face to end face
  P  outside of the step                       D  outside of the long section          M, N  the threads in the step and in the plain end
  Mx2, Nx2  end face to the end of the full thread, not to the end of the bore         R  corner of step and shoulder    2-C  outer edges of D
The D section runs from x = 0 to x = L, the step ends at x = -F.
"""
import re

from runtime.proof.views import Body, View, only, reply, rows

from .check import along_shaft
from .shaft import RULES, THREADS, parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0254_001.pdf"
SIDE, END = (190, 262, 330, 324), (325, 272, 356, 305)            # page points


def _part(code):
    part = parse(code)
    if part.family != "A":
        raise ValueError(f"{part.code}: the proof drawing is registered for the one end stepped, both ends tapped shafts of US p.254 only")
    return part


def records(code):
    return {"threads": {"command": "model.threads", "params": {}}}


def drawing(code):
    part = _part(code)
    return dict(url=URL, page=0, clip=[329.6, 278.7, 350.2, 299.3], stroke_pt=.505, size_mm=(part.d, part.d), plane="x", at=part.length,
                pad=.35, schematic=True, source_html=f'MISUMI 2019 US p.254, end view (<a href="{URL}">PDF</a>)')


def views(code, build):
    part = _part(code)
    row, src = part.row, f"US p.{part.row['page']}"
    body = Body(build["faces"], build["edges"])
    across = body.planes("x")
    x0, x1 = across[0], across[-1]                                 # end faces of the step and of the long section
    step = max((w for w in body.walls("x") if abs(body.reach(w)[0] - x0) < 1e-4), key=lambda w: w.r)
    long = max(body.walls("x"), key=lambda w: w.r)
    shoulder, corner = body.reach(long)
    bores = [w for w in body.walls("x") if w not in (step, long)]
    outer = [x for x in across if any(all(abs(c.r - b.r) > 1e-4 for b in bores) for c in body.circles("x", x))]      # not the ends of the bores
    shoulder_face = only(outer, 3, "end face, shoulder and end face")[1]
    left = only([w for w in bores if abs(body.reach(w)[0] - x0) < 1e-4], 1, "the bore in the step")[0]
    right = only([w for w in bores if abs(body.reach(w)[1] - x1) < 1e-4], 1, "the bore in the plain end")[0]
    threads = sorted(only(along_shaft(reply(build["records"]["threads"], "threads")), 2, "threads along the shaft"), key=lambda t: t[1])
    size = lambda thread: float(re.fullmatch(r"M(\d+(?:\.\d+)?)", thread[0].split("x")[0])[1])
    m, n = size(threads[0]), size(threads[1])

    side = View("side", "side view, p.254. Dashed: the tap drill bores and the full threads.", "x", "z", SIDE)
    side.draw(body, lambda f: "hidden" if hasattr(f, "r") and any(f.coaxial(b) and abs(f.r - b.r) < 1e-4 for b in bores) else "solid")
    for diameter, start, stop in ((m, x0, threads[0][2]), (n, x1, threads[1][1])):
        for z in (-diameter / 2, diameter / 2):
            side.stroke("thread", (start, 0, z), (stop, 0, z))
        side.stroke("thread", (stop, 0, -diameter / 2), (stop, 0, diameter / 2))
    side.span("P", "outside of the step", (x0, 0, -step.r), (x0, 0, step.r), "left", part.p, src + "; nominal, g6 is not modeled")
    side.span("D", "outside of the long section", (x1, 0, -long.r), (x1, 0, long.r), "right", part.d, src + "; nominal, the tolerance is not modeled")
    side.span("Mx2", "end face of the step to the end of the full thread", (x0, 0, -m / 2), (threads[0][2], 0, -m / 2), "below",
              float(RULES["thread_depth"]) * part.m, src)
    side.span("Nx2", "plain end face to the end of the full thread", (threads[1][1], 0, -n / 2), (x1, 0, -n / 2), "below",
              float(RULES["thread_depth"]) * part.n, src)
    side.span("F", "end face of the step to the shoulder", (x0, 0, -step.r), (shoulder_face, 0, -long.r), "below", part.f, src, row=1)
    side.span("L", "shoulder to the plain end face", (shoulder_face, 0, -long.r), (x1, 0, -long.r), "below", part.length, src, row=1)
    side.span("(Y)", "end face to end face", (x0, 0, -step.r), (x1, 0, -long.r), "below", part.f + part.length, src + ": Y = F + L", row=2)
    side.leader("M", "thread in the step", ((x0 + threads[0][2]) / 2, 0, m / 2), (-24, -90), m, part.m, src + ", coarse thread; its size as SolidCraft reports it")
    side.leader("N", "thread in the plain end", ((threads[1][1] + x1) / 2, 0, n / 2), (-40, -90), n, part.n,
                src + ", coarse thread; its size as SolidCraft reports it")
    for letter, bore, value in (("M", left, part.m), ("N", right, part.n)):
        thread = THREADS[str(value)]
        side.value(letter, f"tap drill bore of the {'step' if letter == 'M' else 'plain end'}", 2 * bore.r, float(thread["pilot"]),
                   f"size less pitch (derived), pitch from US p.{thread['page']}")
    limit = "only this limit is printed; modeled sharp, so no result is given"
    side.leader("R", "corner of step and shoulder, measured from the shoulder to the end of the step's cylinder", (shoulder_face, 0, step.r), (-20, -120),
                shoulder_face - body.reach(step)[1], f"{row['r_max']} or less", f"{src}; {limit}")
    side.leader("C", "outer edge of the plain end, along the shaft", (corner, 0, long.r), (12, -30), x1 - corner, f"{row['c_max']} or less", f"{src}, 2-C; {limit}")
    side.value("C", "outer edge of the shoulder, along the shaft", shoulder - shoulder_face, f"{row['c_max']} or less", f"{src}, 2-C; {limit}")
    end = View("end", "end view from the plain end, p.254 (the page puts no letter on it).", "y", "z", END)
    end.draw(body, lambda f: "solid" if hasattr(f, "r") and any(abs(f.r - w.r) < 1e-4 for w in (long, right)) else
             "hidden" if hasattr(f, "r") and abs(f.r - step.r) < 1e-4 else "")
    return [side, end]


def dimensions(code, props, drw, build):
    return rows(views(code, build))


def independent(code, props, build):
    return []                     # no mass or density is printed on p.254


def notes(code, props, drw):
    part = _part(code)
    return ["The page has one drawing for every size: the overlay is its end view scaled to the printed D and shows no bore in the right proportion.",
            "The overlay section is the plain end face, x = L. The side view is not overlaid.",
            f"R {part.row['r_max']} or less and C {part.row['c_max']} or less are upper limits. The model has sharp corners there; they are shown and get no result.",
            "D and P are nominal: the g6, h5 and f8 bands, concentricity and perpendicularity are not modeled.",
            "Threads are cosmetic on a tap drill bore. The bore is deeper than the thread by an amount the page does not print (appearance, approximate).",
            "The drill points the page draws at the ends of the bores are not modeled.",
            "No mass or density is printed on this page; no mass check is made."]
