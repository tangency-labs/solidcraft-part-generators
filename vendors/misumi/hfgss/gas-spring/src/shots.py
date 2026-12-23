"""Camera view for the preview."""


def views(part):
    if not part.tip:
        target, distance = ([5, 0, 13], 90) if part.series == "HFBRA" else ([0, 0, 14], 170)
    else:
        target, distance = [part.size["lmax"] / 2, 0, -4], part.size["lmax"] * 2.2
    return [("", {"target": target, "yaw": -0.6, "pitch": 0.5, "distance": distance})]
