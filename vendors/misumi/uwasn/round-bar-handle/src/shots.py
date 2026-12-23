"""Camera view for the preview: the grip from the front and a little above (the legs stand along Z)."""


def views(part):
    size = max(part.overall, 60)
    return [("", {"target": [0, 0, 20], "yaw": -0.6, "pitch": 0.5, "distance": 2.4 * size})]
