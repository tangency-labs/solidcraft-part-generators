"""Camera view for the preview: the guide stands on its mounting face and is seen from the guiding side, above the slope."""


def views(part):
    deep = part.A if part.design in ("l-shaped", "height-adjusting") else (part.W + part.T if part.design == "pedestal" else part.T)
    corner = part.design in ("l-shaped", "height-adjusting")
    size = max(part.A, part.top, deep)
    return [("", {"target": [deep / 2, part.A / 2 if corner else 0, part.top / 2], "yaw": 0.75, "pitch": 0.6, "distance": 3 * size})]
