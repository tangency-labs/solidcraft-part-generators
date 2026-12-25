"""Camera view for the preview: a three quarter view of the whole shim."""


def views(part):
    return [("", {"target": [55, 55, part.thickness / 2], "yaw": -0.7, "pitch": 0.8, "distance": 260})]
