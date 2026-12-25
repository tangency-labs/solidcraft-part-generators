"""Camera view for the preview: from above, on the side of the foot, so both legs and all holes show."""


def views(part):
    s = part.size
    if part.design == "long":
        size, target = max(part.length, 25), [part.length / 2, 12, 12]
    else:
        size = s["side_a"] if part.design == "bent" else s["width"]
        target = [0, size / 3, size / 3]
    return [("", {"target": target, "yaw": 0.75, "pitch": 0.6, "distance": 2.6 * size})]
