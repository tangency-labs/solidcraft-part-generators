"""Camera view for the preview: a three quarter view of the whole locator."""


def views(part):
    tall = part.a + 40
    return [("", {"target": [40 if part.shape != "straight" else 0, 0, tall / 2], "yaw": -0.7, "pitch": 0.45, "distance": 2.2 * tall})]
