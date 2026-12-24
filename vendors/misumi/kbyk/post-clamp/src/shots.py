"""Camera views: from the reader's side of the page (+Z) and above, so that the front view of the page is recognized."""


def views(part):
    s = part.spec
    if part.family == "parallel":
        middle, reach = [(s["A"] / 2 - s["E"]), s["H"] / 2, 0], max(s["A"], s["B"] + s["H"], part.length or 0)
    else:
        middle, reach = [s["F"] / 2, 0, 0], s["A"]
    return [("", {"target": middle, "yaw": -1.0, "pitch": .5, "distance": 2.6 * reach})]
