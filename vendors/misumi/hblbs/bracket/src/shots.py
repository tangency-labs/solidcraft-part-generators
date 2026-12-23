"""Camera view for the preview: the bracket from the open side."""


def views(part):
    v = part.values
    reach = v.get("leg", v.get("reach"))
    target = [0, reach / 2, reach / 2] if part.design != "hblbs-pivot" else [reach / 2, 0, v["plate_h"] / 2]
    return [("", {"target": target, "yaw": -0.7, "pitch": 0.5, "distance": 3 * reach})]
