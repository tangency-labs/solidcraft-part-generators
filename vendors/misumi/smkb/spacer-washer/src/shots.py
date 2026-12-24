"""Camera view for the preview."""


def views(part):
    d = part.dims
    if part.family in ("smkb", "tasc", "hollow"):
        return [("", {"target": [d["length"] / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.6 * max(d["outer"], d["length"])})]
    return [("", {"target": [0, 0, d["thickness"] / 2], "yaw": -0.5, "pitch": 0.9, "distance": 2.8 * d["outer"]})]
