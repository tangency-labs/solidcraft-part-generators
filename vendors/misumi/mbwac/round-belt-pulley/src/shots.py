"""Camera view for the preview: from above and in front, toward the hub end of a pulley or the open (retaining ring) end of an idler (axis X)."""


def views(part):
    width = part.L if part.design == "pulley" else part.T
    side = -0.7 if part.design == "pulley" else 0.7
    return [("", {"target": [width / 2, 0, 0], "yaw": side, "pitch": 0.45, "distance": 2.8 * max(part.rim_d, width)})]
