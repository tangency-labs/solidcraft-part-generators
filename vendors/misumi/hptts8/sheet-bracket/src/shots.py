"""Camera view for the preview: from above and to the side, so the plate thickness and the bends show."""


def views(part):
    s = part.size
    size = s[{"tee": "bar_l", "cross": "total", "angle": "width", "brace": "total"}[part.design]]
    if part.design == "angle":
        size = max(size, s["foot"])
    target = {"tee": [0, s.get("total", 0) / 2, 0], "cross": [0, size / 2, 0], "angle": [0, size / 3, size / 3], "brace": [0, size / 2, size / 2]}[part.design]
    return [("", {"target": target, "yaw": 0.75, "pitch": 0.6, "distance": 2.6 * size})]
