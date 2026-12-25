"""Camera view for the preview: from above and to the side, so the plate thickness and the bends show."""


def views(part):
    s = part.size
    size = {"strip": s.get("length"), "corner": s.get("leg"), "gusset": s.get("leg"), "angle": max(s.get("width") or 0, s.get("foot") or 0)}[part.design]
    middle = size / 2
    target = {"strip": [0, 0, 0], "corner": [middle, middle, 0], "gusset": [middle, middle, 0], "angle": [0, size / 3, size / 3]}[part.design]
    return [("", {"target": target, "yaw": 0.75, "pitch": 0.6, "distance": 2.6 * size})]
