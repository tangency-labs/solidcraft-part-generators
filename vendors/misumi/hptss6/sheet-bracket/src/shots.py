"""Camera view for the preview: from above and to the side, so the plate thickness and the bends show."""


def views(part):
    s = part.size
    reach = {"strip": "length", "corner": "leg", "gusset": "leg", "tee": "bar_l", "cross": "total", "angle": "width", "brace": "total"}[part.design]
    size = max(s[reach], s.get("foot") or 0)
    middle = size / 2
    target = {"strip": [0, 0, 0], "corner": [middle, middle, 0], "gusset": [middle, middle, 0], "tee": [0, middle, 0], "cross": [0, middle, 0],
              "angle": [0, size / 3, size / 3], "brace": [0, middle, middle]}[part.design]
    return [("", {"target": target, "yaw": 0.75, "pitch": 0.6, "distance": 2.6 * size})]
